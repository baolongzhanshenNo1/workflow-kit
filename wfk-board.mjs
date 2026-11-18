#!/usr/bin/env node
/**
 * wfk-board — issue 驱动工作流的只读看板采集器（零依赖，node 原生）
 *
 * 硬约束（写在 docs/issues/README.md 与 workflow-kit/README.md 里）：
 *   - 只读：不写任何仓库、不调 wfk 的写命令（new/approve/start/gate/finish）。
 *   - 零状态：唯一输出是 board/board.json + 自包含的 board/board.html，删掉无副作用。
 *   - 判定复用 wfk 自己：冲突/僵尸锁/stale 直接取 `wfk scan --json`，不另写一套。
 *
 * 用法：
 *   node wfk-board.mjs                # 采集一次 → board/board.json + board/board.html
 *   node wfk-board.mjs --json         # 只把快照打到 stdout
 *   node wfk-board.mjs --registry x.json --out dir
 */
import fs from 'node:fs'
import path from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const argv = process.argv.slice(2)
const argOf = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d }
const REGISTRY = path.resolve(argOf('--registry', path.join(HERE, 'board.registry.json')))
const OUTDIR = path.resolve(argOf('--out', path.join(HERE, 'board')))
const STDOUT_ONLY = argv.includes('--json')

// ────────────────────────── 通用小工具 ──────────────────────────
const read = (p) => { try { return fs.readFileSync(p, 'utf8') } catch { return null } }
const stat = (p) => { try { return fs.statSync(p) } catch { return null } }
const rel = (p) => path.relative(HERE, p).replace(/\\/g, '/')

/** front-matter（+++ 包裹的 TOML 子集）——只支持账本实际用到的形态：字符串 / 字符串数组 / 布尔 / 数字 */
function parseFrontMatter(text) {
  const m = text.match(/^\uFEFF?\+\+\+\r?\n([\s\S]*?)\r?\n\+\+\+/)
  if (!m) return {}
  const stmts = []
  let cur = null
  for (const line of m[1].split(/\r?\n/)) {
    const kv = line.match(/^([A-Za-z_][\w-]*)\s*=\s*(.*)$/)
    if (kv) { cur = { key: kv[1], val: kv[2] }; stmts.push(cur); continue }
    if (cur) cur.val += '\n' + line
  }
  const out = {}
  for (const { key, val } of stmts) {
    const v = val.trim()
    if (v.startsWith('[')) {
      out[key] = [...v.matchAll(/"((?:[^"\\]|\\.)*)"/g)].map(x => x[1].replace(/\\"/g, '"').replace(/\\\\/g, '\\'))
    } else if (v.startsWith('"')) {
      out[key] = v.slice(1, v.lastIndexOf('"')).replace(/\\"/g, '"').replace(/\\\\/g, '\\').replace(/\\n/g, '\n')
    } else if (v === 'true' || v === 'false') {
      out[key] = v === 'true'
    } else if (/^-?\d+$/.test(v)) {
      out[key] = Number(v)
    } else {
      out[key] = v
    }
  }
  return out
}

/** 从 workflow.toml 里取 [[gate.gX.steps]] 的 name 列表（正则解析，够用且不引依赖） */
function parseGateSteps(toml) {
  const tiers = { g0: [], g1: [], g2: [] }
  if (!toml) return tiers
  const re = /\[\[gate\.(g\d)\.steps\]\]([\s\S]*?)(?=\[\[|$)/g
  for (const m of toml.matchAll(re)) {
    const name = (m[2].match(/^\s*name\s*=\s*"([^"]+)"/m) || [])[1]
    if (name && tiers[m[1]]) tiers[m[1]].push(name)
  }
  return tiers
}

/** 串行资源清单来自仓库自己的 docs/LOCKS.md（`| `resource` | ...` 表格首列） */
function parseLockResources(md) {
  if (!md) return []
  return [...md.matchAll(/^\|\s*`([a-z0-9][a-z0-9-]*)`\s*\|/gm)].map(m => m[1])
}

/** 用 wfk 自己的 CLI 取 scan / list，保证判定与命令行一致（python 可能被 Store 桩顶替，逐级兜底） */
function runWfk(root, args) {
  const script = path.join(HERE, 'wfk.py')
  const attempts = [
    [process.env.WF_PYTHON, [script, ...args]],
    ['python', [script, ...args]],
    ['py', ['-3', script, ...args]],
    ['uv', ['run', '--no-project', '--python', '3.11', '--', 'python', script, ...args]],
  ].filter(([bin]) => bin)
  for (const [bin, argv2] of attempts) {
    const r = spawnSync(bin, argv2, { cwd: root, encoding: 'utf8', timeout: 120000, windowsHide: true })
    if (r.status === 0 && (r.stdout || '').trim().startsWith('{')) {
      try { return { ok: true, data: JSON.parse(r.stdout), via: bin } } catch { /* 落到下一个 */ }
    }
  }
  return { ok: false, data: null, via: null }
}

const nowMs = Date.now()
const fmtDay = (ms) => { const d = new Date(ms); return `${d.getMonth() + 1}-${String(d.getDate()).padStart(2, '0')}` }
const fmtTime = (ms) => { const d = new Date(ms); return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}` }
function ageLabel(ms) {
  if (!ms) return '—'
  const h = (nowMs - ms) / 36e5
  if (h < 1) return `${Math.max(1, Math.round(h * 60))}m`
  if (h < 24) return `${Math.round(h)}h`
  return `${Math.round(h / 24)}d`
}

// ────────────────────────── 采集 ──────────────────────────
const registry = JSON.parse(read(REGISTRY) || '{"projects":[]}')
const projects = []
const issues = []
const events = []
const locks = []
const resources = []
let lastDay = ''

for (const proj of registry.projects) {
  const root = path.resolve(proj.root)
  const onboarded = !!stat(path.join(root, 'workflow.toml'))
  const row = {
    name: proj.name, label: proj.label || proj.name, root, onboarded,
    note: proj.note || '', issues: 0, in_flight: 0, awaiting: 0, conflicts: 0, error: null,
  }
  projects.push(row)
  if (!onboarded) { row.error = '无 workflow.toml（未接入）'; continue }

  // 1) wfk 自己的巡检（冲突 / 僵尸锁 / stale 唯一权威）
  const scan = runWfk(root, ['scan', '--json'])
  row.wfk_via = scan.via
  const S = scan.ok ? scan.data : {}
  if (!scan.ok) row.error = 'wfk scan 调用失败'

  // 2) 账本
  const issueDir = path.join(root, 'docs', 'issues')
  const files = fs.existsSync(issueDir)
    ? fs.readdirSync(issueDir).filter(f => f.endsWith('.md') && !f.startsWith('_') && f.toLowerCase() !== 'readme.md')
    : []
  const toml = read(path.join(root, 'workflow.toml'))
  const gateSteps = parseGateSteps(toml)
  // 日志文件名形如 <ID>-<step>.log，而 ID 自己带连字符（EZI-0003）——不能按第一个 '-' 切，
  // 必须先拿到账本里的 ID 列表，再用 startsWith(ID + '-') 归属。
  const logDir = path.join(root, '.wf', 'gate')
  const logFiles = fs.existsSync(logDir) ? fs.readdirSync(logDir).filter(f => f.endsWith('.log')) : []
  const issueIds = files.map(f => parseFrontMatter(read(path.join(issueDir, f)) || '').id).filter(Boolean)
  const logs = logFiles.map(f => {
    const st = stat(path.join(logDir, f))
    const stem = f.replace(/\.log$/, '')
    const hit = issueIds.find(id => stem.startsWith(id + '-'))
    if (!hit) return null
    return { file: f, id: hit, step: stem.slice(hit.length + 1), mtime: st ? st.mtimeMs : 0, project: proj.name }
  }).filter(Boolean)

  // 3) 串行资源（仓库自己的清单）
  for (const r of parseLockResources(read(path.join(root, 'docs', 'LOCKS.md')))) {
    resources.push({ project: proj.name, resource: r, issue: null, age_s: null, human: /release|deploy/.test(r) })
  }

  for (const f of files) {
    const p = path.join(issueDir, f)
    const raw = read(p) || ''
    const fm = parseFrontMatter(raw)
    if (!fm.id) continue
    const st = stat(p)
    const evidence = Array.isArray(fm.evidence) ? fm.evidence : []
    const verification = Array.isArray(fm.verification) ? fm.verification : []
    const gates = {}
    for (const tier of ['g0', 'g1', 'g2']) {
      const names = gateSteps[tier] || []
      if (!names.length) { gates[tier] = 'na'; continue }
      // 语义对齐 wfk：某一层要「整层通过」。但 when_scope 未命中的步骤会被 wfk skip（不写 evidence），
      // 所以判定取三态而不是"所有步骤都要有 PASS"：
      //   有日志但无 PASS → fail（跑过没过）；有 PASS → pass；两者都没有 → none
      const passNames = names.filter(n => evidence.some(e => String(e).startsWith(`G:${n} PASS`)))
      const myLogs = logs.filter(l => l.id === fm.id)
      const failed = names.filter(n => myLogs.some(l => l.step === n) && !passNames.includes(n))
      gates[tier] = failed.length ? 'fail' : passNames.length ? 'pass' : 'none'
    }
    const worktreeOk = fm.worktree ? !!stat(fm.worktree) : null
    const flags = []
    if ((S.conflicts || []).some(c => c.includes(fm.id))) flags.push({ t: '写作用域冲突', k: 'conflict' })
    if ((S.stale || []).includes(fm.id)) flags.push({ t: 'worktree 已丢', k: 'stale' })
    if (fm.status === 'blocked' || (fm.blocked_by || []).length) flags.push({ t: 'blocked', k: 'blocked' })
    if (fm.status === 'in_review' && st && (nowMs - st.mtimeMs) > 24 * 36e5) flags.push({ t: '待合并 >24h', k: 'stale' })

    issues.push({
      id: fm.id, project: proj.name, title: fm.title || f,
      status: fm.status || 'proposed',
      repo: fm.repo || 'main',
      owner: fm.owner || '',
      branch: fm.branch || '',
      worktree_ok: worktreeOk,
      write_scope: Array.isArray(fm.write_scope) ? fm.write_scope : [],
      assertions: verification.length,
      verification,
      evidence,
      gates, flags,
      age: ageLabel(st ? st.mtimeMs : (fm.updated ? Date.parse(fm.updated) : 0)),
      updated_at: st ? fmtDay(st.mtimeMs) + ' ' + fmtTime(st.mtimeMs) : (fm.updated || ''),
      file: rel(p),
    })
    row.issues++
    if (fm.status === 'in_progress') row.in_flight++
    if (fm.status === 'in_review') row.awaiting++
  }

  for (const l of logs) {
    const iss = issues.find(i => i.id === l.id && i.project === proj.name)
    events.push({
      t: fmtTime(l.mtime), project: proj.name, id: l.id, step: l.step,
      day: fmtDay(l.mtime),
      ok: !!(iss && (iss.evidence || []).some(e => String(e).startsWith(`G:${l.step} PASS`))),
    })
  }

  for (const l of S.locks || []) {
    const [res, iss] = String(l).split('@')
    const r = resources.find(x => x.project === proj.name && x.resource === res)
    if (r) { r.issue = iss || null; r.age_s = l.age_s ?? null } else { locks.push({ project: proj.name, resource: res, issue: iss }) }
  }

  row.conflicts = (S.conflicts || []).length
  row.awaiting_human = S.awaiting_human || []
  row.orphan_locks = S.orphan_locks || []
  row.stale = S.stale || []
}

const count = (s) => issues.filter(i => i.status === s).length
// 真实聚合（演示模式下唯一照实显示的东西，所以必须算准）
const gateRuns = events.length
const todayKey = `${new Date().getMonth() + 1}-${String(new Date().getDate()).padStart(2, '0')}`
const mergedToday = issues.filter(i => i.status === 'merged' && String(i.updated_at || '').startsWith(todayKey)).length
const snapshot = {
  generated_at: new Date().toISOString(),
  generated_local: `${new Date().getFullYear()}-${String(new Date().getMonth() + 1).padStart(2, '0')}-${String(new Date().getDate()).padStart(2, '0')} ${fmtTime(nowMs)}`,
  kpis: {
    proposed: count('proposed'),
    awaiting: count('in_review'),
    in_flight: count('in_progress'),
    stuck: count('blocked') + projects.reduce((n, p) => n + (p.stale ? p.stale.length : 0), 0),
    orphan_locks: projects.reduce((n, p) => n + (p.orphan_locks ? p.orphan_locks.length : 0), 0),
    gate_runs: gateRuns,
    merged_today: mergedToday,
  },
  projects,
  issues,
  resources,
  locks,
  events: events.sort((a, b) => (a.day + a.t < b.day + b.t ? 1 : -1)).slice(0, 12),
  sources: {
    registry: rel(REGISTRY),
    rule: '状态只来自各仓库 docs/issues/*.md；冲突/锁/stale 取自 wfk scan --json',
  },
}

if (STDOUT_ONLY) { console.log(JSON.stringify(snapshot, null, 1)); process.exit(0) }

// ────────────────────────── 出产物 ──────────────────────────
fs.mkdirSync(OUTDIR, { recursive: true })
fs.writeFileSync(path.join(OUTDIR, 'board.json'), JSON.stringify(snapshot, null, 1), 'utf8')
const tplPath = path.join(OUTDIR, 'template.html')
if (!fs.existsSync(tplPath)) {
  console.error(`wfk-board: 缺少前端模板 ${tplPath}`)
  process.exit(2)
}
const html = read(tplPath).replace('/*__BOARD_DATA__*/null', JSON.stringify(snapshot))
const outHtml = path.join(OUTDIR, 'board.html')
fs.writeFileSync(outHtml, html, 'utf8')

console.log(`快照 ${snapshot.generated_at}  →  ${outHtml}`)
console.log(`  项目 ${projects.length}（已接入 ${projects.filter(p => p.onboarded).length}）· issue ${issues.length} · 待批 ${snapshot.kpis.proposed} · 待合并 ${snapshot.kpis.awaiting} · 在跑 ${snapshot.kpis.in_flight} · 卡住 ${snapshot.kpis.stuck} · 僵尸锁 ${snapshot.kpis.orphan_locks}`)
for (const p of projects) {
  console.log(`  ${p.name.padEnd(14)} ${p.onboarded ? `${p.issues} 单 / 在跑 ${p.in_flight} / 待合并 ${p.awaiting}${p.error ? '  [' + p.error + ']' : ''}` : '未接入（无 workflow.toml）'}`)
}

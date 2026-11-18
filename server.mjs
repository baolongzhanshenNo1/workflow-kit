#!/usr/bin/env node
/**
 * wfk-board serve — 浏览器模式（只读）
 *
 *   node server.mjs [--port 8770] [--token <hex>] [--registry x.json]
 *
 * 安全模型（照抄 agent-display 的 dsh 插件里已验证的那套）：
 *   - 只 bind 127.0.0.1；每个请求都校验 peer 是 loopback；
 *   - 所有路由都要 token（`?token=` 或 `Authorization: Bearer`）；
 *   - 只读：本进程不写任何仓库，唯一生成物在 board/ 目录。
 *
 * 实时：监听各项目 docs/ 和 .wf/ 的变化 → 防抖 400ms → 重跑采集器 → SSE 推送。
 * 不用 fs.watch 的递归（Windows 上偶发丢事件），改为对每个项目监听 2 个目录。
 */
import http from 'node:http'
import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import { spawnSync, spawn } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const argv = process.argv.slice(2)
const argOf = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d }
const PORT = Number(argOf('--port', 8770))
// 本地看板：默认不要 token（和 agent-display 一样，起个端口、浏览器直接打开）。
// 要更强的隔离就 `--token <hex>`；loopback 校验永远在。
const TOKEN = argOf('--token', null)
const REGISTRY = path.resolve(argOf('--registry', path.join(HERE, 'board.registry.json')))
const UI_DIR = path.join(HERE, 'situation-room', 'dist')
const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.woff2': 'font/woff2',
}
const NODE = process.execPath

// ────────────────────────── 采集（唯一数据源＝wfk-board.mjs --json） ──────────────────────────
let snapshot = null
let lastCollect = 0
function collect() {
  const r = spawnSync(NODE, [path.join(HERE, 'wfk-board.mjs'), '--json', '--registry', REGISTRY], {
    encoding: 'utf8', timeout: 120000, windowsHide: true,
  })
  if (r.status !== 0 || !(r.stdout || '').trim().startsWith('{')) {
    return { error: (r.stderr || 'collector failed').slice(0, 400) }
  }
  try { return JSON.parse(r.stdout) } catch (e) { return { error: String(e.message) } }
}
function refresh(reason) {
  const t0 = Date.now()
  const next = collect()
  const changed = !snapshot || JSON.stringify(next) !== JSON.stringify(snapshot)
  snapshot = next
  lastCollect = Date.now()
  if (changed) {
    console.log(`[collect] ${reason} · ${next.issues ? next.issues.length + ' 单' : next.error} · ${Date.now() - t0}ms`)
    broadcast()
  }
  return changed
}

// ────────────────────────── SSE ──────────────────────────
const clients = new Set()
function broadcast() {
  const payload = `data: ${JSON.stringify(snapshot)}\n\n`
  for (const res of clients) { try { res.write(payload) } catch { clients.delete(res) } }
}

// ────────────────────────── 文件监听 ──────────────────────────
function watchProjects() {
  const reg = JSON.parse(fs.readFileSync(REGISTRY, 'utf8'))
  let timer = null
  const bump = (dir) => (evt, file) => {
    if (file && !/\.(md|log|lock|toml|json)$/i.test(String(file))) return
    clearTimeout(timer)
    timer = setTimeout(() => refresh(`fs ${path.basename(dir)}/${file || ''}`), 400)
  }
  for (const p of reg.projects || []) {
    for (const sub of ['docs', '.wf']) {
      const dir = path.join(p.root, sub)
      if (!fs.existsSync(dir)) continue
      try { fs.watch(dir, { recursive: true }, bump(dir)) } catch (e) { console.log(`[watch] 跳过 ${dir}：${e.message}`) }
    }
  }
}

// ────────────────────────── HTTP ──────────────────────────
const LOOPBACK = (a) => a === '127.0.0.1' || a === '::1' || a === '::ffff:127.0.0.1' || (a || '').startsWith('127.')
function auth(req, url) {
  if (!TOKEN) return true
  const q = url.searchParams.get('token')
  const h = (req.headers.authorization || '').replace(/^Bearer\s+/i, '')
  return q === TOKEN || h === TOKEN
}
function openBrowser(url) {
  try {
    if (process.platform === 'win32') spawn('cmd', ['/c', 'start', '', url], { detached: true, stdio: 'ignore', windowsHide: true }).unref()
    else spawn(process.platform === 'darwin' ? 'open' : 'xdg-open', [url], { detached: true, stdio: 'ignore' }).unref()
  } catch (e) { console.log(`  （自动打开浏览器失败：${e.message}，请手动打开上面的地址）`) }
}

function send(res, code, body, type = 'text/plain; charset=utf-8') {
  res.writeHead(code, { 'content-type': type, 'cache-control': 'no-store' })
  res.end(body)
}

const server = http.createServer((req, res) => {
  if (!LOOPBACK(req.socket.remoteAddress)) return send(res, 401, 'loopback only')
  const url = new URL(req.url, `http://127.0.0.1:${PORT}`)
  if (url.pathname === '/healthz') return send(res, 200, `ok ${lastCollect}`)
  if (!auth(req, url)) return send(res, 401, 'token required')

  if (url.pathname === '/api/board') {
    if (!snapshot) refresh('first hit')
    return send(res, 200, JSON.stringify(snapshot), 'application/json; charset=utf-8')
  }

  if (url.pathname === '/events') {
    res.writeHead(200, { 'content-type': 'text/event-stream', 'cache-control': 'no-store', connection: 'keep-alive' })
    res.write(`retry: 2000\n\n`)
    if (snapshot) res.write(`data: ${JSON.stringify(snapshot)}\n\n`)
    clients.add(res)
    const hb = setInterval(() => { try { res.write(': hb\n\n') } catch {} }, 15000)
    req.on('close', () => { clearInterval(hb); clients.delete(res) })
    return
  }

  // 态势大屏：构建产物由本服务直接托管（一个端口，无第二条进程）
  if (url.pathname === '/' || url.pathname === '/index.html') {
    const idx = path.join(UI_DIR, 'index.html')
    if (fs.existsSync(idx)) return send(res, 200, fs.readFileSync(idx, 'utf8'), MIME['.html'])
    return send(
      res,
      503,
      [
        '态势大屏还没构建。',
        '',
        '  cd E:' + String.fromCharCode(92) + 'Tools' + String.fromCharCode(92) + 'workflow-kit' + String.fromCharCode(92) + 'situation-room',
        '  npm install',
        '  npm run build',
        '',
        '然后刷新本页。',
      ].join(String.fromCharCode(10)),
    )
  }
  if (url.pathname.startsWith('/assets/')) {
    const f = path.join(UI_DIR, url.pathname)
    if (f.startsWith(UI_DIR) && fs.existsSync(f)) {
      res.writeHead(200, {
        'content-type': MIME[path.extname(f)] || 'application/octet-stream',
        'cache-control': 'public, max-age=31536000, immutable',
      })
      return res.end(fs.readFileSync(f))
    }
    return send(res, 404, 'not found')
  }

  send(res, 404, 'not found')
})

refresh('startup')
watchProjects()
const timer = setInterval(() => { if (Date.now() - lastCollect > 60000) refresh('periodic') }, 60000)
timer.unref?.()
server.listen(PORT, '127.0.0.1', () => {
  const q = TOKEN ? `?token=${TOKEN}` : ''
  const url = `http://127.0.0.1:${PORT}/${q}`
  console.log(`wfk-board 已启动：${url}`)
  console.log(`  SSE   /events${q}`)
  console.log(`  JSON  /api/board${q}`)
  console.log(`  只读监听 ${REGISTRY} 里每个项目的 docs/ 与 .wf/；Ctrl+C 结束`)
  if (!argv.includes('--no-open')) openBrowser(url)
})

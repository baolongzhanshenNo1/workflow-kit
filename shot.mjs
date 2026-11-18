#!/usr/bin/env node
/**
 * wfk-shot — 把当前看板截成 1920×1080（或指定尺寸）PNG，用于封面/图文/视频首帧。
 *
 *   node shot.mjs                        # 真实模式 → board/shot-real-<ts>.png
 *   node shot.mjs --demo                 # 演示模式 → board/shot-demo-<ts>.png
 *   node shot.mjs --w 2560 --h 1440 --out cover.png
 *
 * 前置：先启动 server.mjs（默认 8770）。零依赖：Chrome/Edge headless + CDP。
 */
import fs from 'node:fs'
import path from 'node:path'
import { spawn } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const argv = process.argv.slice(2)
const argOf = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d }
const PORT = Number(argOf('--port', 8770))
const W = Number(argOf('--w', 1920)), H = Number(argOf('--h', 1080))
const DEMO = argv.includes('--demo')
const OUT = path.resolve(argOf('--out', path.join(HERE, 'board', `shot-${DEMO ? 'demo' : 'real'}-${Date.now()}.png`)))
const URL_ = `http://127.0.0.1:${PORT}/${DEMO ? '?demo=1' : ''}`

const CANDIDATES = [
  process.env.CHROME_PATH,
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/usr/bin/google-chrome', '/usr/bin/chromium',
].filter(Boolean)
const bin = CANDIDATES.find(p => fs.existsSync(p))
if (!bin) { console.error('[shot] 找不到 Chrome/Edge；用 CHROME_PATH 指定'); process.exit(2) }

const sleep = ms => new Promise(r => setTimeout(r, ms))
const profile = path.join(HERE, 'board', '.chrome-shot-' + Date.now())
const chrome = spawn(bin, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`,
  `--window-size=${W},${H}`, '--force-device-scale-factor=1', '--hide-scrollbars', '--no-first-run',
  '--no-default-browser-check', '--mute-audio', 'about:blank'], { stdio: 'ignore' })

try {
  let port = null
  for (let i = 0; i < 80 && !port; i++) { await sleep(200); try { port = fs.readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0].trim() } catch {} }
  if (!port) throw new Error('Chrome 未就绪')
  const tgt = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json()
  const ws = new WebSocket(tgt.webSocketDebuggerUrl)
  await new Promise((r, j) => { ws.addEventListener('open', r); ws.addEventListener('error', j) })
  let seq = 0; const pend = new Map()
  ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id) } })
  const send = (me, p = {}) => new Promise(r => { const i = ++seq; pend.set(i, r); ws.send(JSON.stringify({ id: i, method: me, params: p })) })
  const ev = async x => (await send('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true })).result?.result?.value
  await send('Page.enable'); await send('Runtime.enable')
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false })
  await send('Page.navigate', { url: URL_ })
  await sleep(2200)                       // 等首次 SSE 快照 + 光带起动画
  const info = await ev(`({cards:document.querySelectorAll('.card').length,docW:document.documentElement.scrollWidth,docH:document.documentElement.scrollHeight,demo:document.body.classList.contains('demo')})`)
  if (!info || !info.cards) throw new Error('页面没渲染出卡片（server 起了吗？）')
  const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true })
  fs.mkdirSync(path.dirname(OUT), { recursive: true })
  fs.writeFileSync(OUT, Buffer.from(shot.result.data, 'base64'))
  ws.close()
  console.log(`[shot] ${OUT}`)
  console.log(`       ${W}x${H} · 卡片 ${info.cards} · demo=${info.demo} · 页面 ${info.docW}x${info.docH}`)
} finally {
  try { chrome.kill() } catch {}
  try { fs.rmSync(profile, { recursive: true, force: true }) } catch {}
}

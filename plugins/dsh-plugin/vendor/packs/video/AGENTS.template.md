# AGENTS.md —— 视频工程工人红线（wfk · video profile）

给在本仓工作的 agent / 人：这是 **HyperFrames 视频工程 + wfk 工作流**。

1. **只改 `write_scope` 内的文件**；渲染产物写 `out/` 或 `.wf/`（已 gitignore）——
   不要把 mp4/png 提交进仓库（除非卡里写明要入库的资产）。
2. **门禁脚本 `tools/wf_video_gate.py` 是尺子**：不许为了让门禁变绿去改它；
   确实要改，卡 front-matter 写 `gate_config_change` + 合并前用户签 `gate_config_approved_by`。
3. **HyperFrames 合同**（`tools/wf_video_gate.py lint/check` 会逐条查）：
   - 每个限时元素 `class="clip"` + `data-start` + `data-duration`（秒），只在 `[start, start+duration)` 显示；
   - 根合成 `data-duration` 就是成片长度；`data-fps` 默认 30；
   - 每个合成把时间线注册进 `window.__timelines["<data-composition-id>"] = tl`（在 tween 之后）；
   - 禁 `Date.now()` / 未播种 `Math.random()` / `setInterval` / `setTimeout` / `repeat: -1` / 网络请求；
   - 不要 tween `.clip` 的 `display`/`visibility`/`autoAlpha`——动子元素；
   - 资源路径用 `assets/...`（不带前导 `/`）；`<audio>` 必须有 `id`。
4. **门禁前先 commit**（工作区要干净：未跟踪产物会被 preflight 拦）；证据绑 `@HEAD + tree`，
   补提交源码后要重跑那层。
5. 合并由 Leader 走 `wfk merge`；工人不 push 默认分支、不合并。
6. 关账：正文两段写**主仓账本**：
   `wfk note <id> --section 决策记录 --text "..."`（同理 `验证证据`）。
7. 渲染慢，长门禁放后台：`wfk gate <id> g1`（可以 `> .wf/gate.log 2>&1 &`）。

## 本仓门禁

| 层 | 内容 | 谁提供 |
|---|---|---|
| g0 | 静态合同 lint + `hyperframes check --json` | `tools/wf_video_gate.py check/lint` |
| g1 | 渲染 `out/film.mp4` + ffprobe/ffmpeg 断言（时长/分辨率/fps/黑场/亮度） | `tools/wf_video_gate.py render/verify` |
| g2 | 抽帧审计（非黑帧/非纯色，落 `out/frames/*.png` 供人复核） | `tools/wf_video_gate.py frames` |

HyperFrames CLI 查找：`$HYPERFRAMES_CLI` → `.wf/hf_cli.txt` → 常见安装位置 → PATH。

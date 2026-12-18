# 006 · Domains：领域包与门禁引擎 2.0（1.0.0）

wfk 的状态机、证据、合并闸与领域无关——视频、游戏、文档、软件共用同一套账本。
**领域差异只在两处**：`workflow.toml` 的门禁步骤，以及步骤调用的门禁脚本（领域包提供）。

## 领域包（`wfk init --profile`）

```bash
wfk init --profile software   # 默认：compileall + pytest（等价旧行为）
wfk init --profile video      # HyperFrames 视频工程
wfk init --profile game       # Godot 4 工程
```

领域包内容在 `packs/<profile>/`（随工具分发），init 时把 `{{project}} / {{PREFIX}} / {{branch}} /
{{wtroot}} / {{issue_dir}}` 占位符替换后落盘；`AGENTS.template.md` 落盘为 `AGENTS.md`。

| 包 | g0 | g1 | g2 | 必备可执行件 |
|---|---|---|---|---|
| **video** | 静态合同 lint + `hyperframes check --json` | 渲染 `out/film.mp4` + ffprobe/ffmpeg 断言（时长/分辨率/fps/黑场/亮度） | 抽帧审计（非黑帧/非纯色，落 `out/frames/*.png`） | HyperFrames CLI（`$HYPERFRAMES_CLI` / `.wf/hf_cli.txt` / PATH）、ffmpeg/ffprobe |
| **game** | headless 工程加载 + 输出错误扫描（Godot 退出码不可信） | headless 逻辑测试（必须有 `TEST ...` 行，防空跑假绿） | 真机（窗口）试玩录像 + 画面运动断言 + 分辨率/时长 | Godot 4（`$GODOT_BIN` / `.wf/godot_bin.txt` / `E:/Godot/Godot_v*_console.exe`） |

两个包都自带 `tools/wf_video_gate.py` / `tools/wf_game_gate.py`：退出码 0/1 + `$WFK_VERDICT` 结构化裁决。
脚本里的阈值（时长上下限、最小亮度/方差、最小运动量）就是尺子——改阈值要走 `gate_config_change` 声明 + 用户签。

## 门禁引擎 2.0（任意领域可用）

### 1) 结构化裁决：`$WFK_VERDICT`
wfk 给每个运行中的步骤注入环境变量：

| 变量 | 值 |
|---|---|
| `WFK_VERDICT` | `.wf/verdicts/<issue>-<step>-<runid>.json` 路径（先删旧文件） |
| `WFK_TIER` / `WFK_STEP` / `WFK_ISSUE` | 当前层 / 步骤名 / issue id |
| `WFK_ROOT` / `WFK_WT` | 主仓根 / worktree 根 |

步骤往 `$WFK_VERDICT` 写：

```json
{ "ok": true, "message": "human summary", "metrics": {"duration_s": 6.0, "fps": 30} }
```

- `ok: false` **一票否决**退出码 0 的「假绿」（渲染脚本没报错但断言不达标）；
- `ok: true` 不能救非零退出码——退出码优先；
- verdict 路径写进证据行（`verdict=.wf/verdicts/…json`），metrics 随文件留档、`wfk bundle` 会打包。

### 2) 产物清单：`outputs`
```toml
[[gate.g1.steps]]
name = "render"
cmd = "{py} tools/wf_video_gate.py render --out out/film.mp4"
outputs = ["out/film.mp4"]          # 相对 worktree 的 glob，可多个
```
步骤通过后，wfk 对匹配文件算 `sha256` + 字节数，写
`.wf/artifacts/<issue>-<step>-<runid>.json`，证据行追加
`art=<文件数> artsha=<清单 sha8> artman=<清单路径>`。
**声明了 `outputs` 却匹配不到任何文件 = FAIL**（防「渲染脚本假装成功」）。
产物必须落在 gitignore 的目录（如 `out/`、`.wf/`），否则门禁前后的工作区指纹会不一致。

### 3) `ok_exit`
`ok_exit = 0`（默认）或 `ok_exit = [0, 3]`：哪些退出码算通过。`gate` / `verify` 都认。

### 4) 层内并行
```toml
[[gate.g1.steps]]
name = "unit"
cmd = "..."

[[gate.g1.steps]]
name = "lint"
cmd = "..."

[gate.g1]
parallel = true          # 同层步骤并发跑（证据写入有锁保护）
[gate]
parallel_max = 4        # 默认 4
```
串行锁（`serial`）与端口探活（`port`）仍按步骤声明各自生效。合并矩阵按「每个步骤都要有 PASS」判定，与顺序无关。

### 5) 工具链指纹：`env_fingerprint`
```toml
[gate]
env_fingerprint = ["{py} tools/wf_video_gate.py version", "node --version"]
```
gate 时在项目根跑这些命令（`{py}`/`{root}` 会替换），取输出哈希前 8 位写进证据 `env=<sha8>`。
同一份代码在不同 node / ffmpeg / Godot 版本上跑出的绿不是同一件事——指纹让差异可见。
未配置则不加该字段（旧项目零影响）。

## 编排与交接命令

| 命令 | 用途 |
|---|---|
| `wfk next [--json]` | 下一步队列：合并就绪 / 可开工 / 可解阻 / 待批准 / 待补门禁 / 在跑 |
| `wfk brief <id> [--json]` | 一页交接包（卡 + 门禁命令 + 红线 + 同域历史）——派给工人/评审直接用 |
| `wfk audit [--json]` | 账本完整性 + 活跃卡证据健康度（日志在不在、盲评在不在、关闭检查过不过）→ 退出码 0/1 |
| `wfk bundle <id>` | 证据 zip：卡 + 日志 + verdict + 产物清单 + `manifest.json`（逐文件 sha256） |
| `wfk board [-o out.html] [--registry reg.json] [--open]` | 单文件静态看板（单项目 / 多项目），离线可开 |

## 证据行长什么样（1.0.0）

```
G:g1:render PASS 42s clean=yes @a22174d tree=dda5c2e cfg=6e257d8 wfk=1.0.0
  log=.wf/gate/VD-0001-render-20261218-231139-30280.log
  env=160a7b6e verdict=.wf/verdicts/VD-0001-render-….json
  art=1 artsha=1b2c3d4e artman=.wf/artifacts/VD-0001-render-….json
```
`env=` / `verdict=` / `art*=` 都是可选尾巴：没有配置就不出现，旧证据与旧配置不受影响。

## 已验证的实跑样例

仓库外的 `E:/Tools/wfk-demos/` 有两个真跑通的示例：

- `video-demo`（HyperFrames 6 秒片头）：g0→g1→g2 全绿，成片 903 KB / 6.0 s / 1920×1080 / 30 fps / 180 帧 / 无黑场；
  抽帧 6 帧亮度 21–27、方差 8–26，PNG 落 `out/frames/`。
- `game-demo`（Godot 4 小游戏）：g0 工程加载无错；g1 5 条 headless 逻辑测试通过；
  g2 真机试玩 45 帧 960×540 录像，motion=2.39（静止假画面会被判 FAIL）。

两张卡都走完了 `new → approve → start → gate ×3 → review → note ×2 → merge → finish --cleanup`。

### 红侧也验过（门禁会咬人）

| 卡 | 注入的缺陷 | 门禁反应 |
|---|---|---|
| `VD-0002`（video-demo） | 标题字体换非内置族 `Cascadia Mono`（无 `@font-face`） | g0 hf-check FAIL：rc=1 / lint_errors=1 / verdict ok=false；改回后全绿 |
| `GD-0002`（game-demo） | ① `logic.gd` 注入语法错误 ② 语法修好但 `score += 1` → `+= 0` | ① g0 FAIL errors=3（Godot 进程 rc 仍 0）② g1 FAIL passed=2 failed=3；修复后全绿 |

### 已知边界：Video 的 craft 提示不是硬闸

HyperFrames `check` 把 craft 类问题（`text_below_floor` 字号 < 28px、`first_frame_empty` 首帧空）记为 **warning**：`report.ok` 仍为 true、进程 rc 仍为 0。
用 20px 标题实测：craft warn=2 但 `check` PASS——所以视频域真正的硬闸是 **lint + runtime + layout**；字号下限/首帧这类口味问题靠 g2 抽帧 + 人审（或另写一步解析 `.hyperframes/artifacts/checks/*.json` 把特定 craft code 升级成一票否决）。

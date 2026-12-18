# packs/ — 领域包（domain packs）

一个领域包 = 一份 `workflow.toml` 骨架 + 一个门禁脚本 + 给工人看的 `AGENTS.template.md`，随 `wfk` 分发。
`wfk init --profile <name>` 把 `packs/<name>/` 展开到目标仓：文本里的占位符会被替换，
`*.template.md` 落盘时去掉 `.template`（因为 `AGENTS.md` 是 agent 指令文件，不能直接命名为 AGENTS.md 分发）。

## 包契约（新增一个 profile 只需照做）

| 路径（相对包根） | 必须 | 作用 |
|---|---|---|
| `workflow.toml` | 是 | 项目差异：`[repos] [worktree] [verify] [gate] [policy] [metrics]` |
| `tools/<name>_gate.py` | 推荐 | 门禁脚本：子命令 + `$WFK_VERDICT` 结构化裁决（exit 0/1） |
| `AGENTS.template.md` | 是 | 落盘为 `AGENTS.md`：红线、命令、该域专属注意事项 |
| `docs/issues/_template.md` | 是 | 账本卡模板（front-matter 字段与 `wfk new` 一致） |
| `docs/LOCKS.md` | 推荐 | 该域的串行资源（如 `godot-window` / `hyperframes-render`） |
| `docs/issues/README.md` | 否 | 不提供则用 `wfk_init.py` 的通用 `ISSUE_README` |

占位符：`{{project}}` `{{PREFIX}}` `{{branch}}` `{{wtroot}}` `{{issue_dir}}`；TOML 里写 `{py}` / `{root}` 由 wfk 运行时替换。

## 门禁约定

- 层名用 `g0 . g1 . g1.5 . g2 ...`；`require_visible_merge` 取最后一层。
- g0 快（秒级）：静态合同 / 工程加载；g1 是主验证（测试或行为断言）；g2 是「真机」证据（渲染/截图/录像/抽帧）。
- 会弹窗口或独占渲染器的步骤声明 `serial`；慢步骤放 `timeout`；产物写 `out/` 并在 `outputs` 声明（`out/` 必须进 `.gitignore`）。
- 门禁脚本把结论写 `$WFK_VERDICT`（`{ok, message, metrics}`）：`ok:false` 能否决退出码 0；
  退出码非 0 仍算失败；`metrics` 会被 `wfk bundle` 一起打包。
- 不知道可执行件在哪：环境变量 → `.wf/<tool>_bin.txt` / `.wf/<tool>_cli.txt` → 常见安装位置 → PATH；找不到就 die 并说清怎么配。

## 已有包

- `video/` — HyperFrames：g0 静态合同 lint + `hyperframes check --json`；g1 `render` + ffprobe/ffmpeg 媒体断言；g2 抽帧亮度/方差审计（`out/frames/*.png`）。
- `game/` — Godot 4：g0 headless 工程加载 + 输出错误扫描（退出码不可信）；g1 headless 逻辑测试（必须有 `TEST` 行）；g2 窗口试玩录像 + 运动断言（`serial="godot-window"`）。

示例仓库：`E:/Tools/wfk-demos/video-demo`（VD-0001）与 `E:/Tools/wfk-demos/game-demo`（GD-0001），两张卡都已 merged，可对照抄配置。

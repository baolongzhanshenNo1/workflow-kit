# AGENTS.md —— 游戏工程工人红线（wfk · game profile）

给在本仓工作的 agent / 人：这是 **Godot 4 工程 + wfk 工作流**。

1. **只改 `write_scope` 内的文件**；试玩录像/截图写 `out/`（gitignore 已含）——
   不要把大二进制提交进仓库（除非卡里写明要入库的资产）。
2. **门禁脚本 `tools/wf_game_gate.py` 是尺子**：不许为变绿去改它；
   确实要改，卡 front-matter 写 `gate_config_change` + 合并前用户签 `gate_config_approved_by`。
3. **Godot 退出码不可信**：脚本 Parse Error 也 exit 0——`project-check` 解析输出里的
   `SCRIPT ERROR:` / `ERROR:` / `Parse Error`，写坏脚本一定红。
4. **逻辑测试**：`res://tests/test_runner.gd`（extends SceneTree，`_initialize()` 跑断言，
   打印 `TEST ... ok=true/false` 并 `quit(0|1)`）。必须真打 TEST 行，空跑不算过。
5. **真机试玩** g2 会弹一个 960×540 的窗口录 45 帧（约 2–3 秒）——别在录的时候动它；
   `serial = "godot-window"` 已声明串行锁（见 docs/LOCKS.md）。
6. **门禁前先 commit**（工作区必须干净）；证据绑 `@HEAD + tree`，改源码后重跑该层。
7. 合并由 Leader 走 `wfk merge`；工人不 push 默认分支、不合并。
8. 关账：正文两段写**主仓账本**：
   `wfk note <id> --section 决策记录 --text "..."`（同理 `验证证据`）。

## 本仓门禁

| 层 | 内容 | 命令 |
|---|---|---|
| g0 | 工程加载（headless）+ 输出错误扫描 | `wfk gate <id> g0` |
| g1 | headless 逻辑测试 | `wfk gate <id> g1` |
| g2 | 真机试玩录像 + 画面运动断言 | `wfk gate <id> g2` |

Godot 查找：`$GODOT_BIN` → `.wf/godot_bin.txt` → `E:/Godot/Godot_v*_console.exe` → PATH。

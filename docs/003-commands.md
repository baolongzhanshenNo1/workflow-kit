# 003 · Commands

| 命令 | 作用 |
|---|---|
| `wfk new "标题" --scope src/** --verify "A1 ..."` | 建 issue（`proposed`），顺带做写作用域冲突检查 |
| `wfk approve <ID>` | 逐条校验验收断言可执行 / `write_scope` / `kind`·`moves_metric`（+ 卡级 `gate_tiers` 须有用户签 `tiers_approved_by`）；`proposed`/`blocked` → `approved` |
| `wfk list [--status in_progress] [--json]` | 列账本；`--json` 给机器 |
| `wfk scan [--json]` | 巡检：待决策 / 在跑 / 卡住 / 写冲突 / 老化（`[policy].aging`）。`--json` 输出**不含时钟**、**不含老化段**，专供 cron monitor |
| `wfk start <ID> [--owner dev-a]` | 建 `feat/<ID>` 分支 + worktree + 跑 bootstrap，状态转 `in_progress` |
| `wfk gate <ID> g0\|g1\|g1.5\|g2\|g2.5 [--doc x.docx] [--template t.docx]` | 跑门禁；g1 按改动路径选测试子集；g2 自动取串行锁；`--doc` 省缺=账本卡自身，g2 层卡无 ```g2 块明确红（不是 skip） |
| `wfk gate <ID> status` | **完成矩阵**：每层证据（含 tree/clean）、缺失原因、`ready_for_merge` |
| `wfk calibrate <ID> [g2]` | 在当前树跑测量步骤落 `C:` CALIB 基线证据行：不判过/不过、不要求干净树；步骤带 `WFK_CALIBRATE=1`，harness 可切测量模式；合并闸复核 CALIB 必须测在**分支基树**（基线=改动前读数） |
| `wfk merge <ID>` | 合并到默认分支；账本-only 冲突自动解：`ledger_model=2` 的卡**以主仓为准**（分支账本改动丢弃，留档 `.wf/merge/<ID>.dropped.md`），无标记旧卡按「front-matter 取主仓、正文取分支」拼接；代码冲突不自动解，直接拒绝 |
| `wfk finish <ID>` | 关闭前检查（决策记录 / 验证证据 / 状态），不通过拒绝 |
| `wfk finish <ID> --merged --cleanup` | `wfk merge` 之后收尾：置 `merged` + 移除 worktree + 回填 `merged_sha`；先验 `git merge-base --is-ancestor`，代码没进默认分支就拒绝 |
| `wfk finish <ID> --merged --manual-merge` | 人工 git merge 的显式例外：**要求账本里有 `manual_merged_by` 用户签字**（签字 = 本单跳过矩阵重算与候选树验证） |
| `wfk block <ID> --by <其他卡> [--reason ...]` | 阻塞；`blocked_by` 被 `start`/`unblock` 真正检查 |
| `wfk unblock <ID> [--force]` | 解除阻塞；阻塞项未闭环时需 `--force`（留痕） |
| `wfk drop <ID> --reason "..."` | 丢弃 issue（必须写理由） |
| `wfk verify [--only corpus,full]` | **全局体检**：按 `[[verify.steps]]` 跑，日志落 `.wf/verify/`，打印可直接粘进账本的摘要；不绑 issue、不翻状态；`ok_exit` 可配置 |
| `wfk review <ID> --verdict PASS\|BLOCK --by <谁> --note "<理由>"` | 记盲评回执；`--verdict BLOCK`（理由 ≥10 字）把 `in_review` 退回 `in_progress` 并 `rework+1` + `rework_log`；`review_required_kinds` 命中的 kind 合并前须有 @HEAD 的 PASS |
| `wfk review-pack <ID>` | 输出盲评包（正文剔除「决策记录」「验证证据」两段） |
| `wfk note <ID> --section 决策记录\|验证证据 [--text …] [--file f] [--append]` | 写**主仓账本**正文段（0.9.0 账本单一来源；在 worktree 里跑也写主仓） |
| `wfk recover [--force]` | 摆回即红（g1.5）残留标记：默认预览，`--force` 强制还原（只读命令不会触发恢复） |
| `wfk stats [--since D] [--json]` | kind 占比、缺视觉合并、回工率、中位墙钟、成本、盲评率。只读 |
| `wfk next [--json]` | **下一步队列**：合并就绪（in_review+矩阵齐）/ 可开工（approved）/ 可解阻 / 待批准 / 待补门禁 / 在跑（1.0.0） |
| `wfk brief <ID> [--json]` | **一页交接包**：卡 + 写作用域 + 断言 + 红线 + 各层门禁命令 + 同域历史卡（1.0.0） |
| `wfk audit [--json]` | **账本健康**：关闭检查 / merged_sha / 回执 / 证据日志存在性 / 盲评时效；退出码 0=PASS 1=有 error（1.0.0） |
| `wfk bundle <ID> [-o out.zip]` | **证据包**：卡 + 日志 + verdict + 产物清单 + `manifest.json`（逐文件 sha256）（1.0.0） |
| `wfk board [-o out.html] [--registry reg.json] [--open]` | **静态看板**：单文件 HTML（单项目 / 多项目注册表），离线可开（1.0.0） |
| `wfk selftest` | 跑 kit 自带测试（`tests/`，不依赖任何项目配置） |
| `wfk init [--profile software\|video\|game] [--prefix XXX] [--force]` | 给任意 git 仓铺脚手架：`workflow.toml` + 账本 + `AGENTS.md` + `LOCKS.md`（gitignore 自动补）；`--profile` 铺领域包（video=HyperFrames / game=Godot，见 006） |

## 门禁步骤 2.0（1.0.0，领域无关）

`[[gate.<tier>.steps]]` 除 `name/cmd/timeout/cwd/env/when_scope/serial/port` 外新增：

| 字段 | 作用 |
|---|---|
| `ok_exit = 0 \| [0, 3]` | 哪些退出码算通过（gate 与 verify 都认） |
| `outputs = ["out/*.mp4"]` | 产物清单：sha256+字节数写 `.wf/artifacts/…json`，证据带 `art=/artsha=/artman=`；声明了但 0 匹配 = FAIL |
| `[gate.<tier>] parallel = true` | 同层步骤并发（`[gate] parallel_max = 4`）；证据写入有锁保护 |
| `[gate] env_fingerprint = ["node --version"]` | 工具链指纹：输出哈希前 8 位写证据 `env=` |
| `$WFK_VERDICT` 环境变量 | 步骤写 `{ok, message, metrics}` JSON：`ok:false` 能否决退出码 0 的假绿；指针写证据 `verdict=`（详见 006） |

## 辅助文件降噪（0.7.3，issue #6）

`[[tests.aux]]` 声明"改动它们不该触发全量回退"的辅助文件与可选冒烟测试：

```toml
[[tests.aux]]
scope = ".gitignore"          # glob，可多条
tests = ["check.py"]          # 可选：改动全为 aux 时只跑这些冒烟

[[tests.aux]]
scope = "node_modules/three/**"   # 没配 tests：不触发回退，但仍全量（安全默认）
```

- aux 命中的文件不计入"未映射 → 回退全量"触发名单（混合改动里源码映射照常生效）；
- 改动**全部**是 aux 且配了 `tests` → 只跑声明的冒烟；没配 → 仍全量并提示怎么降噪。

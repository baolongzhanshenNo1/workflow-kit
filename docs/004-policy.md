# 004 · Policy & contract

## 账本政策（`[policy]`）

| 键 | 默认 | 作用 |
|---|---|---|
| `require_executable_assertions` | true | `approve` 逐条校验 `verification`：`A<n>: <命令>`（首词在白名单 `CMD_TOKENS`）或 `MANUAL: by= how=` |
| `require_kind` | true | `kind=unclassified` 不许 approve（engine / measure / process / hygiene） |
| `require_metric_for_engine` | true | engine 类必须有 `moves_metric` |
| `visual_required_for` | `["engine"]` | 合并前必须有绑分支 HEAD 的 `G:g2:` 证据，否则要用户 `visual_skipped_by` 签字 |
| `required_tiers` | `default=["g0","g1","g1.5"]`，engine 加 `g2` | 完成矩阵：每层都要有当前 HEAD + 当前树 + 干净 的 PASS 才算 ready（EarlyZ 另给 engine 加 `g2_5`、measure 加 `g3`） |
| `review_required_kinds` | `[]`（不强制） | 这些 kind 合并前必须有绑 @HEAD 的 PASS 盲评回执（EarlyZ = `engine`+`measure`）；BLOCK 会退回并记回工 |
| `kinds` | 内置 5 种（engine/measure/process/hygiene/unclassified） | 可声明的 kind 白名单；新种类只改配置，不必升 wfk 版本（EarlyZ 多 `release`） |
| `aging` | 无（不报） | `{ proposed_days, in_progress_days }`：`wfk scan` 文本老化段阈值；`--json` 不含 |
| `ledger_model` | 1 | `2` = 账本单一来源：`wfk start` 给新卡写 `ledger_model=2`，正文走 `wfk note` 写主仓账本，`merge` 以主仓为准（分支账本丢弃留档 `.wf/merge/<id>.dropped.md`）；缺省旧模型，旧卡按卡上无标记走旧语义 |

卡级覆盖：账本 front-matter 的 `gate_tiers` 与 kind 默认矩阵不同时，必须有用户签的 `tiers_approved_by`（否则 approve / gate / merge 一律 exit 2；同值不算覆盖）。

> 空列表语义：键**不存在**才用默认值；显式写 `[]` = 关掉。

## 门禁前置

任一不过 → exit 2，不写 PASS：

- 状态必须 `in_progress`；工作区必须干净（放行 `docs/issues/` 与 `.wf/`）；
- `workflow.toml` 相对基线有改动必须声明 `gate_config_change`；
- 改动面必须落在 `write_scope`、不命中 `[forbidden]`；
- 改 `tests/**` 必须有 `allow_test_changes` + `test_change_reason`。

## 契约

- **先提交协议再开工**：`workflow.toml`、`docs/issues/`、`AGENTS.md` 必须先进默认分支——worktree 从默认分支切出，没提交就等于新 worktree 里没有门禁配置。
- **账本即真相**：状态写在 markdown 的 TOML front-matter（`+++` 包裹），不建数据库。任何会话 `wfk list` 就能接手。
- **编号按文件名保号**：发号看 `docs/issues/` 文件名而非解析成功的内容；账本解析失败时 `wfk new` 直接拒绝发号（防同号双卡——实测事故入档）。
- **测试选择不做关键词兜底**：只认 `[tests].map` 显式映射，没命中就是 `[tests].default`。关键词兜底会挑出与改动无关的测试，制造「绿了但没测到」的假象。
- **`finish --cleanup` 只点名清理自己的 worktree 路径，禁通配**（实测事故：通配清到在用的 worktree）。

## 门禁步骤字段（1.0.0）

步骤除 `name / cmd / timeout / cwd / env / when_scope / serial / port` 外还认：

| 字段 | 取值 | 含义 |
|---|---|---|
| `ok_exit` | 整数或整数数组（默认 0） | 哪些退出码算 PASS |
| `outputs` | 字符串数组（worktree 相对 glob） | 产物清单；匹配不到任何文件 = FAIL；产物目录必须在 `.gitignore` 里（指纹才不乱） |
| `[gate.<tier>] parallel` | bool（默认 false） | 同层步骤并发；`[gate] parallel_max` 默认 4 |
| `[gate] env_fingerprint` | 字符串数组（shell 命令，`{py}`/`{root}` 会替换） | 工具链指纹 → 证据 `env=<sha8>`，未配不写 |
| 环境 `$WFK_VERDICT` | 文件路径（wfk 注入） | 步骤写 `{ok, message, metrics}`；`ok:false` 一票否决；证据带 `verdict=` |

`_steps_signature`（配置漂移比对）已含 `outputs` / `parallel` / `ok_exit`：改这些也算改尺子。

# workflow-kit — issue 驱动工作流的机械层

> **wfk 0.6.3** — 本仓就是工作流工具本体（`git log` 即工具演进史）。
> 版本语义：`0.x` 阶段。`0.4` = 可信度加固（证据 / 完成矩阵逐步骤 / 改动面审计 / 尺子体检 G3）；
> `0.5` = 证据绑工具版本（`wfk=<ver>`，工具改过 → 旧证据自动失效）；
> `0.6` = 审计链耐久（日志 run-id + 轮转 / 盲评时效进合并闸 / merge 回执 / 原子锁 / `[metrics]` 白名单）；
> `0.6.1` = 证据层名归一（CLI 点号 `g2.5` → 证据/矩阵一律 TOML 键形 `g2_5`；首飞实撞修复）；
> `0.6.2` = **正确性修复**（外部评审 19 反例全数转拒绝）：查询命令只读化、恢复走 PID 活性 +
> 变异哈希安全闸；gate 执行前后树指纹（运行中被改 = 无效运行）；merge 前候选合并树验证
> （`[gate.merge_check]`）；同提交最新盲评定夺（BLOCK 翻案）；账本先校验后替换 + 乐观并发 +
> 换行转义；步骤 env 与 verify 同构造；证据有效性改 tree 绑定（**纯账本提交不再烧证据**）；
> 默认 engine 矩阵补 g2。
> `0.7.0` = **Phase 2：`wfk init` 脚手架 + workflow-kit 自举第二实例**（0.6.3=并发与语义包）：锁换 OS 互斥原语（同资源双持在原语层
> 不可能，进程死自动释放，心跳/墓碑协议整体退役）；scope 交集保守证明（`a*.py`×`*b.py` 误放行修复）；
> when_scope 按**实际改动文件**计算且 merge 侧重算「不涉及」SKIP；pick_tests 未映射兜底全量；
> 证据消费 cfg 身份 + `log=` 必填 + 主干配置演进拒并（R18）；验收断言 `@step:` 绑定（merge 硬拦）；
> merge 回执拓扑四验；发号独占创建。
> 看板与情景室（`board/`、`situation-room/`）是独立项目，已被 `.gitignore` 排除。


一个文件（`wfk.py`，标准库，无依赖）+ 每个项目一份 `workflow.toml`。
协议在项目的 `docs/issues/README.md`，本工具只负责机械部分：账本读写、worktree 生命周期、门禁分层、串行锁。

## 能力矩阵（2026-11-18）

| 能力 | 档位 | 说明 |
|---|---|---|
| issue 状态机 / worktree 生命周期 | **enforced** | 工具实际执行 |
| gate 前置（干净树 / 状态 / 配置漂移 / 改动面审计） | **enforced** | 任一不过 exit 2，不写 PASS |
| 完成矩阵（`required_tiers`，skip ≠ pass，空层 = 配置错误） | **enforced** | `in_review` 由矩阵算出来，不由"这次跑了哪层"决定 |
| 合并闸（按分支 HEAD 重算 + 配置变更签字 + 关闭检查前移） | **enforced** | 见 `wfk merge` |
| `write_scope` / `[forbidden]` / `tests/**` 审计 | **enforced** | segment 级路径匹配 |
| `blocked_by` 依赖 | **enforced** | `start` 会拦；`unblock` 校验阻塞项状态 |
| 证据五件套（commit/tree/clean/cfg/**wfk 版本**） | **enforced** | 老格式、旧尺子版本的证据都不再被认 |
| 账本原子写入（tmp + fsync + replace） | **enforced** | 写一半不会留下截断账本；0.6.2 起新内容**先解析校验再替换**（非法序列化原文件一字节不动）+ 加载指纹比对（并发写拒绝覆盖） |
| 只读命令零副作用 / 恢复安全闸 | **enforced** | 0.6.2：`list/scan/stats/gate status` 不触发恢复；自动恢复须变异进程已死且当前内容==记录的变异哈希；`wfk recover` 显式处置（`--force` 才覆盖） |
| 合并候选树验证 | **enforced** | 0.6.2：`[gate.merge_check]` 步骤在冻结 base 的临时 worktree 上跑合并结果，通过且主干未动才真合并；两侧各改一半、组合非法必被拦 |
| 证据有效性 tree 绑定 | **enforced** | 0.6.2：同一源码树上的证据永远有效（sha 只做溯源）——分支纯账本提交不再烧掉整套证据 |
| 日志 run-id + 轮转 | **enforced** | 重跑不覆盖旧日志（`log= 指针永远可回放`）；merge 校验指针真实存在；`[gate].log_keep` 控制保留份数 |
| merge 回执 / 盲评时效 | **enforced** | `wfk merge` 写 `merge_receipt`；盲评只对绑定的提交有效，分支动了必须重评或用户豁免 |
| `[metrics]` 指标白名单 | **enforced** | approve 校验 `moves_metric` 必须是声明过的指标（`"前缀.*"` 通配派生指标） |
| 锁 | **enforced** | O_EXCL 独占创建 + token compare-and-delete；僵尸锁走墓碑 rename 原子回收 |
| 端口 / 跨仓 / POSIX | **未实现** | 端口只打印提示；跨仓拆串行 issue；POSIX 无测试基质 |

## 版本管理

远端仓：**https://github.com/baolongzhanshenNo1/EarlyZ-workflow-kit**（PRIVATE，`main` 分支，tag 形如 `v0.5.0`）。
本目录（`E:\Tools\workflow-kit`）就是真相仓的 working copy。

- **改行为就要升版本**：`wfk.py` 顶部 `__version__` 一改，历史证据立刻失效，所有在跑 issue 必须重跑对应层。
  这不是麻烦，是要的：尺子变了、结论不能还算数。
- **发布 = 打 tag**：`git tag -a vX.Y.Z -m "..."`；`wfk --version` 可自证。
- **不纳入仓**：`board/`、`situation-room/`（各 67M/119M，独立项目）、`__pycache__`、`*.bak-*`、`.wf/`。
- 装在 `E:\Tools\workflow-kit`，PATH 上的 `wfk` 调用；改完跑 `wfk selftest`（tests/ 随包，31 条；条数以运行输出为准）。

## 安装（一次性）

```powershell
# 加进用户 PATH（不要用 setx，它有 1024 字符截断老坑）
$p=[Environment]::GetEnvironmentVariable('Path','User'); [Environment]::SetEnvironmentVariable('Path',"$p;E:\Tools\workflow-kit",'User')
```

装完**新开一个终端**（当前窗口的 PATH 不会刷新），然后 `wfk list`。

命令叫 `wfk` 而不是 `wf`：Windows 的 `PATHEXT` 含 `.MSC`，`C:\Windows\System32` 又排在用户 PATH 之前，`wf` 会命中系统自带的 `WF.msc`（防火墙控制台）——表现为"命令没输出"，实际弹了个 MMC 窗口。

`wfk.cmd` 自己解析 Python 3.11+（本机 `python` 是 Microsoft Store 桩，直接调用返回 9009）：顺序是 `WF_PYTHON` 环境变量 → uv 缓存里的 3.11 → `uv run --no-project --python 3.11` 兜底。要固定解释器就 `set WF_PYTHON=C:\path\python.exe`。

## 命令

| 命令 | 作用 |
|---|---|
| `wfk new "标题" --scope earlyz/latex/** --verify "A1 ..."` | 建 issue（`proposed`），顺带做写作用域冲突检查 |
| `wfk list [--status in_progress] [--json]` | 列账本；`--json` 给机器 |
| `wfk scan [--json]` | 巡检：待决策 / 在跑 / 卡住 / 写冲突 / 僵尸锁。`--json` 输出**不含时钟**，专供 cron monitor 做变化检测 |
| `wfk start EZI-0007 [--owner dev-a]` | 建 `feat/EZI-0007` 分支 + worktree（`E:/wt/<repo>-<id>`）+ 跑 bootstrap，状态转 `in_progress` |
| `wfk gate EZI-0007 g0\|g1\|g2 [--doc x.docx] [--template t.docx]` | 跑门禁；G1 自动按改动路径选测试子集；G2 自动取串行锁 |
| ↳ 步骤占位符 | `{py}` `{tests}` `{id}` `{wt}` `{root}` `{doc}` `{template}` `{issue}`；缺 `--doc`/`--template` 时该步骤 **skip**（不假绿也不报错） |
| `wfk merge EZI-0007` | 合并分支到默认分支；**自动解决账本 md 的冲突**（front-matter 取主仓保住门禁证据，正文取分支保住决策记录）。代码冲突不自动解，直接拒绝 |
| `wfk finish EZI-0007` | 关闭前检查（决策记录 / 验证证据 / 状态），不通过拒绝 |
| `wfk verify [--only corpus,full]` | **全局体检**：按 `[[verify.steps]]` 顺序跑（如 语料/全量 pytest），日志落 `.wf/verify/`，最后打印**可直接粘进账本的摘要**。不绑 issue、不翻状态；`ok_exit` 可配置（如语料 exit 1 表示"有 FAIL 项"属预期） |
| `wfk finish EZI-0007 --merged --cleanup` | 人工合并之后置 `merged` 并移除 worktree；**先验 `git merge-base --is-ancestor <branch> <base>`，代码没进默认分支就拒绝**（防止"账本说合并了、代码没进去"）；回填 `merged_sha` |
| `wfk finish EZI-0007 --merged --manual-merge` | 人工 git merge 的收尾：**要求账本里有 `manual_merged_by` 用户签字**。手工合并是**显式的人工例外**——签字即代表用户为本单跳过 `wfk merge` 的矩阵重算与候选树验证，例外必须在合并汇报里写明；没有回执也没有签字的 `finish --merged` 一律拒绝 |
| `wfk stats [--since D] [--json]` | **产品/尺子/流程分开数**：kind 占比、缺视觉合并、回工率、中位墙钟、成本、盲评率。只读、允许时钟（`scan --json` 仍 clock-free） |
| `wfk review EZI-0007 --verdict PASS\|BLOCK --by <谁> --note "<理由>"` | 记录一次盲评结论，写进账本 `review` 字段，不翻状态；BLOCK 必带 >=10 字理由 |
| `wfk gate EZI-0007 status` | **完成矩阵**：每层证据（含 tree/clean）、缺失原因、`ready_for_merge`。不给 tier 则按必需层跑 |
| `wfk block EZI-0007 --by EZI-0005 [--reason ...]` | 阻塞；`blocked_by` 现在会被 `start`/`unblock` 真正检查 |
| `wfk unblock EZI-0007 [--force]` | 解除阻塞；阻塞项未 merged/dropped 时需 `--force`（留痕） |
| `wfk drop EZI-0007 --reason "..."` | 丢弃 issue（必须写理由） |
| `wfk selftest` | 跑 kit 自带测试（`tests/`，不依赖任何项目配置） |

### 账本政策（`[policy]`，2026-11-17）

| 键 | 默认 | 作用 |
|---|---|---|
| `require_executable_assertions` | true | `approve` 逐条校验 `verification`：`A<n>: <命令>`（首词在白名单 `CMD_TOKENS`）或 `MANUAL: by= how=` |
| `require_kind` | true | `kind=unclassified` 不许 approve（engine/measure/process/hygiene） |
| `require_metric_for_engine` | true | engine 类必须有 `moves_metric` |
| `visual_required_for` | ["engine"] | 合并前必须有 `@<分支 HEAD>` 的 `G:g2:` 证据；否则要用户写 `visual_skipped_by` 签字 |
| `required_tiers` | 见下 | **完成矩阵**：`{ default = ["g0","g1","g1.5"], engine = ["g2"] }`——每层都要有当前 HEAD + 当前树 + 干净 的 PASS 才算 ready |

> **空列表语义（2026-11-18 修）**：键**不存在**才用默认值；显式写 `[]` 表示关掉。
> 旧实现 `kwargs or ["engine"]` 把 `[]` 当"没配"，于是 `visual_required_for = []` 关不掉视觉闸（N-3）。

### 证据与完成判定（2026-11-18 加固）

```
G:<tier>:<step> PASS <dur>s clean=yes @<短 sha> tree=<树 sha> cfg=<配置 blob> wfk=<版本> log=<相对路径>
```

| 字段 | 证明什么 |
|---|---|
| `@sha` | 哪个提交 |
| `tree=` | 实际被测试的树（脏工作区在 preflight 就被拒跑，E-01） |
| `clean=yes` | 执行前后 HEAD 与工作区指纹一致（0.6.2 起含运行中变脏检测——命令中途改源码即使退出 0 也记 FAIL） |
| `cfg=` | 用的是哪一份 `workflow.toml`（尺子身份，E-02） |
| `wfk=` | 哪一版工具产出的（0.5 起强制；改了工具没重跑 = 证据失效） |

**门禁前置**（任一不过 → exit 2，不写 PASS）：状态必须是 `in_progress`；工作区必须干净（放行 `docs/issues/` 与 `.wf/`）；
`workflow.toml` 相对基线有改动时必须声明 `gate_config_change`；改动面必须落在 `write_scope`、
不命中 `[forbidden]`、改 `tests/**` 必须有 `allow_test_changes` + `test_change_reason`。

**合并闸**：按**分支 HEAD** 重算矩阵（不只看状态字段），并检查配置漂移需 `gate_config_approved_by` 签字；
`finish` 的正文检查（决策记录 / 验证证据）**前移到合并前**，避免"代码进主干、账本关不掉"。

## 契约

- **先提交协议再开工**：`workflow.toml`、`docs/issues/`、`AGENTS.md` 必须先进默认分支——worktree 是从默认分支切出去的，没提交就等于新 worktree 里没有门禁配置。
- **账本即真相**：状态写在 `docs/issues/*.md` 的 TOML front-matter（`+++` 包裹），不建数据库。任何会话 `wfk list` 就能接手。
- **编号按文件名保号**：`wfk new` 发号看的是 `docs/issues/` 下的文件名，不是解析成功的内容——
  解析失败的账本也占住自己的号。且只要有账本解析失败，`wfk new` **直接拒绝发号**（2026-11-17
  实测事故：`worktree` 路径反斜杠没转义 → 0037 解析失败 → 又发了一个 0037，仓库里两条同号）。
- **项目差异只在 `workflow.toml`**：换项目只改配置，不改本工具。
- **门禁分层**：G0 语法/类型 → G1 按路径选出的 pytest 子集 → G2 视觉真机（持 `word-com` 锁串行）。
- **锁**：`<repo>/.wf/locks/<resource>.lock`，30s 心跳，180s 未更新视为僵尸锁并回收。取不到锁**不许等**。
- **测试选择**：只认 `[tests].map` 的显式映射；没命中就是 `[tests].default`（通常全量）。**不做关键词兜底**——那会挑出一批与改动无关的测试，制造"绿了但没测到改动面"的假象。
- **worktree 运行时数据**：`[worktree] links = ["output"]` 会在 `start` 时给每棵 worktree 建 junction 指回主仓的 gitignored 目录（几千个样张不可能复制）。兄弟仓库同理，在 `E:/wt/` 下建一次 junction。
- **全量在哪跑**：默认在 worktree。`[gate] full_suite_in = "main"` 是兜底——只在分支已合入默认分支时生效，否则等于拿主仓旧代码跑绿。
- **占位符**：`{py}` 主仓 venv python、`{tests}` 选中的测试、`{doc}` 文档、`{id}`、`{wt}`、`{root}`。

## 设计约束（别加功能，除非第二项目证明了必要）

不做插件系统、不做配置 DSL、不做服务、不做 UI、不建数据库。
状态用 markdown + TOML front-matter：可 diff、可 review、可 grep，人和 agent 都能读能改。

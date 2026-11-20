# workflow-kit 0.6.2 正确性修复计划

> **状态：已全部执行完毕（2026-11-21）**——selftest 79/79 绿（含 13 条新回归，评审反例逐条转拒绝）；tag v0.6.2。

> 依据：外部评审（gpt6.2 astra，2026-11-20）19 个反例探针 + 我方实机核对。
> 铁律不变：单文件 stdlib、不加角色、不做编排、Markdown 账本。
> 原则：把评审反例逐条变成"明确拒绝"；修完一次打包发版（0.6.2）。

## 修复项（按代码区域分组执行）

| # | 缺陷 | 修复设计 | 验收（反例转拒绝） |
|---|---|---|---|
| 1 | F01·P0 查询命令触发破坏性恢复 | `recover_inflight_mutation` 拆两态：list/scan/stats/gate-status 只读不还原（只提示）；其余命令先查 **PID 活性**（活着=正在跑，绝不碰）→ 有 mutated_sha256 的路径**哈希预检**（当前内容==记录变异才 checkout；不符拒绝保留标记）；旧格式标记（无哈希）不自动 checkout，走显式 `wfk recover`（--force 才覆盖） | 存活 PID 标记下查询 0 字节改动；新内容≠记录变异→拒绝覆盖；部分失败不谎报全恢复 |
| 2 | F02 gate 运行中被改仍 clean=yes | run_step 执行前后各取 HEAD+git status 指纹；变了→证据记 FAIL（`post-dirty`），不写 clean=yes；merge 闸不认 | 步骤改源码退出 0 → 无效运行，merge 拒收 |
| 3 | F14 gate 忽略步骤 env | 抽 `_step_env()`（verify 同款：空值=删除变量），run_step 接线 | 步骤 env `PYTHONPATH=""` 在 gate 生效 |
| 4 | F11 先替换后解析 + 换行转义 + 并发丢更新 | 序列化→**先解析校验再替换**；toml_escape 补 \n\r\t；Issue 记加载时文件哈希，save 前磁盘哈希变了→拒绝写并要求重读（乐观并发） | 非法内容保存失败原文件逐字节不变；双写者后者显式报错不静默吞 |
| 5 | F15 分支纯账本提交烧证据 | 证据有效性核心改 **tree 绑定**（tree= 相同即有效，sha 只做溯源）；账本目录本就排除在 tree 外 → 账本提交不再触发重跑；改源码→tree 变→仍失效。合并闸日志指针检查收窄到"当前 tree 的有效证据行" | 分支上纯账本提交→证据仍有效不重跑；源码改动→仍失效 |
| 6 | F06 同 SHA 先 PASS 后 BLOCK 仍可合 | 取当前提交的**最新一条**评审记录定夺；BLOCK 生效；无记录显示"未评审"（不与 PASS 混同；`review_required_kinds` 配置门默认空=不强制） | 同 SHA PASS→BLOCK 必拦；解阻须显式 waive |
| 7 | F03 验证的是分支不是合并结果 | merge 前冻结 base SHA→临时 worktree 里 merge 分支→（账本冲突同款自动解）→跑 `[gate.merge_check]` 步骤→复核 base 未动→才真合并；未配置则显式提示不静默 | X/Y 单侧合法、组合非法 → 推进主干前被拦 |
| 8 | F07 默认 engine 矩阵缺 g2 | `required_tiers` 默认档 engine 补 g2（对齐 docstring 与 visual_required_for）；示例配置补完整 [policy]；用到的 kind 无显式 policy 时打印提示 | 无配置的 engine issue 有效矩阵含 g2 |
| 9 | selftest 夹具不查 git returncode | 测试辅助 `_git` 断言 returncode（评审环境 32/33 的根因） | 异构环境（git 2.55）自测不再因夹具误报 |
| 10 | F13/F 文档与版本 | README 手工合并口径改真话；VERSION.txt 随发版再生成；导出排 __pycache__ | 包内自述与实现零分歧 |

## 配套

- 上述每项移植评审探针为正式回归测试（tests/test_wfk.py 增 ~10 条，红转绿）。
- earlyz 仓 `scripts/revert_check.py` 标记升级 v2（写 mutated_sha256）——单列小提交，不进 0062 分支。
- 0.6.1→0.6.2 版本跃迁照旧烧旧证据（版本绑定语义不变）；发版后 campaign 内在跑的 issue 重跑门禁属预期。

## 执行序

1→2→3→4→5→6→7→8（按代码区域分组，减少重读）→9 回归测试全量自测→10 文档/版本/导出→tag v0.6.2。

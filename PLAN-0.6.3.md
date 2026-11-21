# PLAN-0.6.3 —— Phase 2 多实例前必修包（外部评审 B 类锁定项）

对应评审（2026-11-20，gpt6.2 astra，19 反例 R01-R19）中的 B 类：多实例/第二项目接入前
不修就会在并发与语义层塌方的一族。0.6.2 已清 A 类八条；本包是第二道正确性闸。
铁律：动工具的改动**一次打包发版**——本文件全部项进 0.6.3。

| # | 项 | 缺陷 | 修复设计 | 验收（反例转拒绝） |
|---|---|---|---|---|
| F04/R02/R03 | 锁族 | 同 issue 第二申请者回收**活动锁**（双持）；墓碑 rename 与并发重建交错，旧 owner 删新 owner 的锁 | 整个 token/心跳/墓碑协议废弃，换 OS 互斥原语：Windows `msvcrt.locking` / POSIX `fcntl.flock`。获取即互斥（同进程双句柄也拒）；进程死（含 kill -9）内核关句柄自动释放；锁文件持久复用，元数据仅供展示 | `test_lock_atomic` 重写：同进程双持 SystemExit、跨进程持有拒、持有者退出立即可获 |
| F10/R05 | glob 交集 | 旧「见证路径」算法证不出不相交：`src/a*.py` × `src/*b.py` 都能命中 `src/ab.py` 却报无重叠 | 保守证明 `_scopes_provably_disjoint`：逐段比较，两段都字面且不同 → 不相交；任何通配/`**`/一侧提前结束 → 按可能重叠处理；大小写不敏感 | `test_scope_overlap_conservative` + new 冲突提醒吃到该交集 |
| F08/R08 | when_scope | 声明 scope 与条件 scope 字符串互测：声明 `src/**`、实际改 `src/api/new.py`、条件 `src/api/**` → 被判「不涉及」 | gate/run 侧按**实际改动文件**计算；bootstrap（无 diff）退保守交集；merge/status 侧按 base...branch 真实 diff **重算**「不涉及」SKIP——蔓延进 scope 的旧 SKIP 翻脸要求补跑 | `test_when_scope_runs_on_actual_files` + `test_skip_recompute_after_scope_creep` |
| F09/R04 | pick_tests | 部分映射悄悄跑子集：改动文件不在任何 map scope → 静默逃过测试 | `[tests].strict_map`（默认 true）：任何未映射改动文件 → 回退默认全量并点名；改动本身是测试文件 → 并入选择 | `test_unmapped_change_falls_back_to_default` |
| F05/R12/R13/R18 | cfg/log 消费 | 证据行里的 `cfg=`/`log=` 写了没人读；主干演进改步骤命令，分支旧证据照样进主干 | tier_state 有效性三增收：cfg 身份一致、`log=` 必填、尺子版本（既有）；merge 侧身份取**候选树**（合并后治理配置）；R18：候选必需层步骤签名 vs 分支证据配置签名不一致 → 拒并要求先并主干重跑 | `test_r18_main_cfg_advance_blocks_merge` |
| F12/R19 | 断言绑定 | merge 只看 gate 层覆盖率，验收断言本身真没真跑过无人验证 | `assertion_coverage`：可执行断言必须 `@step:<层>.<步骤>` 绑定且当前树有有效 PASS；MANUAL 回执 by=/how= 值非空；new 阶段警告、merge 阶段硬拦 | `test_assertion_coverage_binding` |
| F13 后半 | 回执拓扑 | `merge_receipt` 只认 `wfk@` 前缀——死字符串照样盖章 | 拓扑验证：回执 sha 必须存在、必须是合并提交（双父）、第二父是本分支、且在主干历史里 | `test_receipt_topology`（死串/单亲/真回执三态） |
| R07 残余 | 并发发号 | 两个并发 `wfk new` 扫到同一最大号 → 重号；旧 write_text 覆盖，输家整张卡消失 | 独占创建 `open(..., "x")` + 撞号重发重写（≤5 次）；同号文件存在 → 跳下一号绝不覆盖 | `test_exclusive_numbering_no_clobber` |

## 执行记录

- [x] Lock OS 原语重写（含 scan 僵尸概念移除、threading 依赖删除）——同进程/跨进程/退出释放三态实测过
- [x] `_scopes_provably_disjoint` + `scope_overlap` 保守化 + find_conflicts 自动受益
- [x] run_step when_scope 实际文件 + bootstrap 保守交集 + tier_state SKIP 重算 + merge 侧 base...branch diff
- [x] pick_tests strict_map 兜底 + 改动测试文件并选
- [x] tier_state cfg/log 消费 + 尺子版本过滤恢复（splice 误删自查补回）+ `wfk=` 版本闸
- [x] 候选树无条件化 + R18 步骤签名对比 + 合并闸/断言覆盖改用候选 cfg 身份（次序重构：候选块先于合并闸）
- [x] assertion_coverage + validate_verification MANUAL 值非空 + new 警告/merge 硬拦
- [x] finish 回执拓扑四验（存在/双父/父为分支/在主干）
- [x] cmd_new 独占发号
- [x] Regression063 回归类 8 条（含夹具 commit 修正：附加步骤须先进主干提交，worktree 才检得到）
- [x] 夹具裸断言全部 MANUAL 化（0.6.3 起 merge 会硬拦未绑定断言，夹具跟着新语义走）

## 版本语义

- 0.6.0 = 审计链耐久；0.6.1 = 证据层名归一；0.6.2 = 正确性修复包（A 类八条，19 反例转拒绝）
- **0.6.3 = 并发与语义包（B 类锁定项，多实例前必修）**；下一站 Phase 2（wfk init + 第二实例）

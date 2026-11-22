+++
id = "WFK-0001"
title = "init-自举验收-干净clone全链冒烟"
status = "merged"
kind = "process"
repo = "main"
branch = "feat/WFK-0001"
worktree = "E:\\Tools\\_wt\\main-WFK-0001"
write_scope = ["scripts/**"]
blocked_by = []
budget_tokens = 40000
cost_tokens = 65000
cost_wall_min = 8
rework = 0
moves_metric = ""
expected_delta = ""
visual_skipped_by = ""
gate_config_change = "g1 步骤 pytest→unittest discover（kit 无 venv/无 pytest，unittest 是自测原生跑器）"
gate_config_approved_by = "用户（代合授权 2026-11-15 + 对话指令 2026-11-22「继续下一步」：g1 跑器换型放行）"
allow_test_changes = ""
test_change_reason = ""
review = ""
owner = "leader"
created = "2026-11-22"
updated = "2026-11-22"
verification = ["A1: MANUAL: by=Leader how=把 workflow-kit clone 到新目录后 wfk init+new+approve+start+gate g0 全链复跑零改动通过"]
evidence = ["G:g0:compileall PASS 0s clean=yes @cb7ea98 tree=1fcce36 cfg=6649c3b wfk=0.6.3 log=.wf/gate/WFK-0001-compileall-20261122-100653-416.log", "G:g1:pytest FAIL 0s @cb7ea98 tree=1fcce36 cfg=6649c3b wfk=0.6.3 log=.wf/gate/WFK-0001-pytest-20261122-100654-17232.log", "G:g0:compileall PASS 0s clean=yes @207146d tree=083f925 cfg=d50adf3 wfk=0.6.3 log=.wf/gate/WFK-0001-compileall-20261122-100732-5672.log", "G:g1:unittest PASS 324s clean=yes @207146d tree=083f925 cfg=d50adf3 wfk=0.6.3 log=.wf/gate/WFK-0001-unittest-20261122-101258-22332.log"]
merged_by = "wfk-merge"
merge_receipt = "wfk@5e5361d"
merged_sha = "5e5361d"
+++
## 背景

v0.7.0 自举后第二实例需要一次"开箱即用"验收：干净 clone 带着已提交实例，必须不经任何手工修补就能跑完整 issue 周期。

## 验收断言

A1: MANUAL: by=Leader how=干净 clone（E:/Tools/workflow-kit → scratch）复跑：①wfk init 拒绝覆盖（一行干净报错零 Traceback）②new/approve/start/gate g0 全链零改动通过

## 触达路径

纯验收单：不改任何源码；预期触碰面=零（g1 跑器换型是验收中发现的真实缺口，另行声明签字）。

## 验证方式

process 类：g0（compileall）+ g1（unittest discover 全量）。

## 决策记录

- 自举验收以**干净 clone** 为准：clone 自带已提交实例（v0.7.0），`wfk init` 必须拒绝覆盖——init 的价值在"铺新仓"，已有实例时拒绝就是正确行为。实测拒绝报错干净零 Traceback。
- 全链冒烟在 clone 内零改动完成：new（clone 自己发号 WFK-0002）→ approve → start → gate g0 全部通过；clone 与其 worktree 验后即清。
- 验收揪出真实缺口：kit 无自有 venv，{py} 兜底解释器无 pytest → g1 步骤 pytest→unittest discover（自测原生跑器，selftest 同款），cfg 变更已声明并签字。
- 事故一笔：验收收尾清理 glob 误删本单在用 worktree main-WFK-0001——git worktree prune + re-add 重建。教训：共享 worktree 根下清理必须点名路径，禁通配。

## 验证证据

- A1 MANUAL: by=Leader how=干净 clone（→ D:/Hermes/cache/scratch/wfk-selftest-clone）复跑：init 拒绝已有实例报错干净；new(WFK-0002)/approve/start/gate g0 全链零改动通过（矩阵仅 g1 待跑，g0 绿）。
- G0（compileall wfk.py wfk_init.py tests）PASS @207146d；G1（unittest discover 全量 125 条）PASS → in_review（矩阵齐）。
- g1 首跑失败留证：pytest 缺模块（无 venv 机 {py} 兜底）→ cfg 变更换 unittest 后全绿。

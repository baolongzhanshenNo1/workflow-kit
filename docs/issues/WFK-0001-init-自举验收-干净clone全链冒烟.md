+++
id = "WFK-0001"
title = "init-自举验收-干净clone全链冒烟"
status = "proposed"
kind = "process"
repo = "main"
branch = ""
worktree = ""
write_scope = ["scripts/**"]
blocked_by = []
budget_tokens = 40000
cost_tokens = 0
cost_wall_min = 0
rework = 0
moves_metric = ""
expected_delta = ""
visual_skipped_by = ""
gate_config_change = "g1 步骤 pytest→unittest discover（kit 无 venv/无 pytest，unittest 是自测原生跑器）"
gate_config_approved_by = "用户（代合授权 2026-11-15 + 对话指令 2026-11-22「继续下一步」：g1 跑器换型放行）"
allow_test_changes = ""
test_change_reason = ""
review = ""
owner = ""
created = "2026-11-22"
updated = "2026-11-22"
verification = ["A1: MANUAL: by=Leader how=把 workflow-kit clone 到新目录后 wfk init+new+approve+start+gate g0 全链复跑零改动通过"]
evidence = []
+++
## 背景

（为什么要做这件事；现状与证据。）

## 验收断言

A1: {py} -m pytest -q tests @step:g1.pytest

## 触达路径

（改动会落在哪些文件/模块；跨仓协作写清双仓。）

## 验证方式

（按 kind 选门禁层：process→g0/g1；engine→补 g2/g2.5；measure→g3。）

## 决策记录

（开工时留空；关闭前必填——只写"对方还不知道的"。）

## 验证证据

（关闭前必填；断言必须绑定 @step:<层>.<步骤>。）

## 决策记录

- 自举验收以**干净 clone** 为准：clone 自带已提交实例（v0.7.0），`wfk init` 必须拒绝覆盖（一行干净报错，零 Traceback）——init 的价值在"铺新仓"，已有实例时拒绝就是正确行为。
- 全链冒烟在 clone 内零改动完成：new（clone 自己发号 WFK-0002）→ approve → start → gate g0 全部通过；clone 与其 worktree 验后即清。
- 事故一笔：验收收尾的清理 glob `rm -rf 'E:/Tools/_wt/main-'*` 误删了本单在用 worktree main-WFK-0001——已 `git worktree prune` + `git worktree add ... feat/WFK-0001` 重建 @3ba157e。教训：共享 worktree 根目录下的清理必须点名路径，禁通配。

## 验证证据

- A1 MANUAL: by=Leader how=干净 clone（E:/Tools/workflow-kit → D:/Hermes/cache/scratch/wfk-selftest-clone）复跑：①init 拒绝已有实例报错干净；②new/approve/start/gate g0 全链零改动通过（矩阵仅 g1 待跑，g0 绿）。
- 附加发现：clone 内 `wfk new` 正常发号（WFK-0002），worktree 建在配置指定的 E:/Tools/_wt，与母实例隔离零串扰。

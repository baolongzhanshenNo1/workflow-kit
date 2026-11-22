+++
id = "WFK-0001"
title = "init-自举验收-干净clone全链冒烟"
status = "in_review"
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

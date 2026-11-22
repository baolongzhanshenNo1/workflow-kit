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
gate_config_change = ""
gate_config_approved_by = ""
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

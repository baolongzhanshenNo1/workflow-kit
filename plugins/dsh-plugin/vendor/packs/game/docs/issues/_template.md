+++
id = "{{PREFIX}}-0000"
title = "模板（新建账本正文从这里长出来）"
status = "proposed"
kind = "engine"
write_scope = []
budget_tokens = 60000
not_covered = "（本卡故意不验什么——approve 展示、merge 必填非空）"
verification = []
+++

## 背景

（为什么改这个玩法/数值/关卡；现状与目标。）

## 验收断言

A1: {py} tools/wf_game_gate.py logic-test --script res://tests/test_runner.gd @step:g1.logic-test

## 触达路径

（改哪些 `scripts/`、`scenes/`、`project.godot`……）

## 验证方式

（g0 工程加载 → g1 headless 逻辑测试 → g2 真机试玩录像审计。）

## 决策记录

（开工时留空；关闭前必填：做了什么、否决了什么、为什么。少于 20 字 `wfk finish` 会拒绝。
`ledger_model = 2` 的卡用 `wfk note <ID> --section 决策记录 --text "…"` 写**主仓账本**。）

## 验证证据

（关闭前必填：gate 输出摘要 / 试玩录像路径 / verdict metrics。
同上走 `wfk note <ID> --section 验证证据 --text/--file`。）

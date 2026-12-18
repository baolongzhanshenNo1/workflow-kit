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

（为什么要改这条片：现状问题 / 要表达什么 / 参考镜头。）

## 验收断言

A1: {py} -m pytest -q tests @step:g1.logic 示例：改成你的断言
（视频卡常用：`A1: {py} tools/wf_video_gate.py verify --file out/film.mp4 @step:g1.media-verify`）

## 触达路径

（改哪些合成/`compositions/*.html`、`assets/`、样式变量……）

## 验证方式

（g0 合同 → g1 渲染+媒体断言 → g2 抽帧审计；成片在 `out/film.mp4`。）

## 决策记录

（开工时留空；关闭前必填：做了什么、否决了什么、为什么。少于 20 字 `wfk finish` 会拒绝。
`ledger_model = 2` 的卡用 `wfk note <ID> --section 决策记录 --text "…"` 写**主仓账本**。）

## 验证证据

（关闭前必填：gate 输出摘要 / 成片路径 / 抽帧 PNG 路径 / verdict metrics。
同上走 `wfk note <ID> --section 验证证据 --text/--file`。）

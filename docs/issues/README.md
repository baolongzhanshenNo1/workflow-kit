# 账本协议（docs/issues/）

- 每个 issue 一张卡：`WFK-<编号>-<slug>.md`，TOML front-matter + 正文（可 diff/可 grep）。
- 生命周期：`wfk new`（proposed）→ `approve`（断言逐条校验）→ `start`（建 worktree+分支，in_progress）
  → `gate g0/g1/...`（证据绑定 HEAD+树）→ `merge`（读分支卡关账段）→ `finish --merged --cleanup`。
- 关账段（决策记录/验证证据）**双仓都要写**；merge 读的是分支卡。
- 改 `workflow.toml` 必须在卡 front-matter 声明 `gate_config_change` + 合并时 `gate_config_approved_by`
  签字——尺子不能被测方悄悄改。
- 写作用域重叠的 issue 并行前必须串行或改 scope（`wfk new` 会自动提醒）。

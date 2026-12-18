# 串行资源表（docs/LOCKS.md）

真机/全局资源在此登记；`wfk gate` 的步骤声明 `serial = "<资源名>"` 时全局串行，
取不到锁**不许等**（直接失败，记 blocked 后串行）。

- `godot-window`：真机试玩录像会弹窗口（960×540，45 帧约 2–3 秒）；`wfk gate <id> g2`
  的 `playtest-capture` 步骤已声明该锁，同一时刻只允许一个真机试玩。
- 其它资源按需增删；没有就留空。

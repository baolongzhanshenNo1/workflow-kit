# 串行资源表（docs/LOCKS.md）

真机/全局资源在此登记；`wfk gate` 的步骤声明 `serial = "<资源名>"` 时全局串行，
取不到锁**不许等**（直接失败，记 blocked 后串行）。

- `hyperframes-render`：需要独占渲染/截图资源时，在步骤上声明 `serial = "hyperframes-render"`。
- `word-com` / `godot-window` 等其它域的资源按需增删；没有就留空。

# AGENTS.md —— 工人红线（wfk 实例）

给在本仓工作的 agent / 人：命令面就这些，别绕开状态机。

1. **门禁在跑，两仓一字不动**——包括账本 commit：证据绑定 HEAD+树，任何并行改动
   直接把在跑的门禁作废（F02），整链重录。
2. **卡字段链 start 后、gate 前一次写齐**：`g2_5_cases` / `gate_config_change` /
   `allow_test_changes` / `write_scope` 后补一次 = HEAD 移动一次 = 证据全 stale 一次。
3. **worktree 里有未提交改动，绝不 `git checkout <branch> -- .`**——它会把未提交
   补丁整棵吞掉（未跟踪文件幸存，红得比你以为的晚）。
4. 长跑门禁一律后台 + 大 timeout；前台 420s 超时腰斩会留 revert 残骸。
5. 合并闸签字不可自签：`gate_config_approved_by` 必须是用户落款（或用户明示的
   代合授权 + 当日指令）。
6. 验收断言必须可执行绑定 `@step:<层>.<步骤>`；MANUAL 断言 `by=`/`how=` 非空。

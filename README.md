# workflow-kit

> wfk 是一套给 AI agent 用的**生产工作流引擎**：把任意一个 git 仓库变成「issue 卡驱动 + 可机械验证 + 证据绑提交」的工作流。
> 软件、文档、视频（HyperFrames）、游戏（Godot）共用同一套状态机与门禁——领域差异只是一个 `workflow.toml` 和一份门禁脚本。
>
> 它来自我们与 coding agents 的真实量产：EarlyZ 排版引擎、视频片头、Godot 小游戏都跑在这套流程上。

一个改动立一张卡：**改哪里**（`write_scope`）、**怎么验收**（`verify` 断言）写死在卡上；改动在独立 worktree 里做，
过按层门禁（g0 语法 → g1 测试/行为 → g1.5 摆回即红 → g2 真机视觉/试玩/抽帧 → g2.5 语料对照），
每层 PASS 绑定 `@提交 + tree + 配置 + 工具版本 + 工具链指纹`；合并闸按分支 HEAD 重算矩阵，过不了不许进主干。
**说完成不算完成——完成矩阵说了算，矩阵由证据算出。**

它也是一种与 agent 协作的方式：**占人尽可能少的注意力，给尽可能多的可信改动。** 人只在批准与合并两处出现，
其余判断交给可机械执行的断言。设计取舍见 [docs/000-philosophy.md](docs/000-philosophy.md)。

## 接入

```bash
git clone https://github.com/baolongzhanshenNo1/workflow-kit
python wfk.py selftest          # 全量自测（约 8 分钟）
cd <你的仓库>
python <path-to>/wfk.py init --profile software   # 或 video / game
```

只用 Python 3.11+，零依赖。Windows 上命令叫 `wfk` 不叫 `wf`：`PATHEXT` 含 `.MSC`，`wf` 会命中系统自带的防火墙控制台（WF.msc）。

## 1.0 能做什么

| 能力 | 命令 |
|---|---|
| 卡的完整生命周期（new → approve → start → gate → review → note → merge → finish） | `wfk new/approve/start/gate/review/note/merge/finish` |
| 门禁引擎 2.0：步骤写 `$WFK_VERDICT` 结构化裁决、`outputs` 产物清单（sha256）、`ok_exit`、层内 `parallel` 并发、`env_fingerprint` 工具链指纹 | `[[gate.<tier>.steps]]` |
| 领域包：video（HyperFrames 合同检查 / 渲染 + ffprobe 断言 / 抽帧审计）、game（Godot 工程加载 / headless 逻辑测试 / 真机试玩录像） | `wfk init --profile video\|game` |
| 编排：下一步队列 / 一页交接包 | `wfk next` · `wfk brief <id>` |
| 治理：账本健康审计 / 证据包 zip（manifest sha256） | `wfk audit` · `wfk bundle <id>` |
| 多项目静态看板（单文件 HTML，离线可开） | `wfk board --registry reg.json` |
| 只读巡检 / 统计 / 验证 | `wfk scan` · `wfk stats` · `wfk verify` |

## Documentation

按序号读，后篇只建在前篇上：

- [000 Philosophy](docs/000-philosophy.md)：为什么存在，它怎么被验证
- [001 Workflow](docs/001-workflow.md)：卡的一生、门禁分层、证据格式
- [002 Capabilities](docs/002-capabilities.md)：能力矩阵（enforced / 未实现）
- [003 Commands](docs/003-commands.md)：命令速查
- [004 Policy & contract](docs/004-policy.md)：账本政策、证据五件套、契约
- [005 Versions](docs/005-versions.md)：版本史
- [006 Domains](docs/006-domains.md)：领域包、verdict 协议、产物清单、看板

## Development

`python wfk.py selftest`（`tests/` 随包，不依赖任何项目配置）。

## License

[MIT](LICENSE)

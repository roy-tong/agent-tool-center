# 自动化营销组件项目

> 目标：把分散在 AgentMeasure 各处的营销自动化资产（X/邮件已跑通、Reddit/LinkedIn 缺失）
> 梳理、抽象成一个**独立、完整的自动化营销组件服务**。
> **GitHub 正本：https://github.com/roy-tong/Growovo**（旧名 marketing-ops-automation；在授权与平台边界内执行增长任务）。
> 起点：2026-10-04。外部正本已恢复到 `代码仓库/mkt-automation/`（本地兼容目录名），当前挂载版本为 v0.17.1；渠道进度与功能边界以仓库 `docs/feature-status.md` 为准，不在本目录重复维护。

## 目录

| 文件/目录 | 说明 |
|---|---|
| `自动化营销组件.html` | **展示入口**（双击打开；5 篇文档合并，左侧文档树） |
| `01-现状梳理-20261004.md` | 资产盘点：4 处目录、3 种机制、实测数字、事故教训 |
| `02-架构设计-20261004.md` | 五层抽象 + 六原语 + 四横切件 + 统一写路径 + 数据三件套 |
| `03-渠道接入设计-20261004.md` | Email 双通道 / Reddit CDP / LinkedIn 半自动 Tier 设计 |
| `04-迁移路线-20261004.md` | P0-P6 阶段、通过标准、风险停止条件 |
| `05-产品方案-目标驱动与三形态-20261004.md` | **升级需求整合**：目标驱动规划层 / 客群层 / 四通道显式抽象 / MCP·CLI·Skill 三形态产品方案 |
| `06-平台风控与账号限额-20261004.md` | **风控调研落档**：X/LinkedIn/Reddit/Email 频率风控与账号类型限额（官方口径亲核+证据分级）、风控信号第一响应、通道储备库（RESERVE×6）与降级决策表 |
| `07-用户视角完善清单-20261004.md` | 四时刻（首用/日常/出事/复盘）卡点盘点 + 分级 backlog |
| `08-GitHub经营管线-20261012.md` | **GitHub 渠道并入**：api 通道首发（audit/inbox/search 读=PROVEN，reply 写路径=UNVERIFIED）；经营管线闭环（雷达→体检→规划→人审→执行→响应→复盘）；skill `github-project-ops` 入库 `skills/`；演进 P10-P13 |
| `代码仓库/mkt-automation/` | 代码（本地兼容目录名沿用；GitHub 当前仓库为 Growovo，旧 remote 重定向不等于当前入口） |

## 当前验证状态（诚实口径）

- 外部正本 v0.17.1 全量离线测试 1954 项通过；`python3 mkt.py demo` 通过。
- `contacts sync --provider twenty|mautic` 已接官方只读 API：默认预览，`--apply` 才写本地 Contacts；保留去重、DNC 与证据准入，不建立第二执行联系人库。
- Postiz 发布适配位于内容生产线，默认 dry-run；Growovo 真实外联仍走自己的审批、配额、suppress、回执与未知结果保护。
- 渠道 PROVEN / PORTED / UNVERIFIED 状态以代码仓库现行文档为准；历史 P0–P13 记录只作背景，不冒充当前验证。

## 关联资产（不动，只收编）

- 上游：`../AgentMeasure/代码仓库/x-ops-automation/`（X 渠道 vendor 来源，GitHub 保持原名未动）
- 模式来源：`../AgentMeasure/市场推广/GTM工作区/newoutreach/`（SMTP+门禁）、
  `../AgentMeasure/市场推广/邮件营销-20260910/`（状态机+千人千面）
- 本目录 01-07 文档为**内部工作区文档，不随仓库分发**（含资产盘点与内部路径），仓库内自含 README/schemas.md

# 工具中心（agent-tool-center）

第一方 skill、管线和工具产品的唯一存放点。所有 agent 端（ZCode / codex / dsh / 其他）通过稳定路径或符号链接引用这里的资产，不再各自维护副本。

本仓库收录**第一方且未单独建仓**的资产；已有独立仓库的产品和第三方 skill 不在本仓库内（见下表"外部链接"列）。

## 目录

```
├── skills/          原子 skill（第一方实体 / 产品仓库挂载 / 第三方）
├── 01-单环节能力/        单一处理环节的可执行工具
├── 02-多能力组件/        多个环节编排成的组件
└── 03-场景解决方案/      端到端场景方案
```

**外部产品仓库**：[Askovo](https://github.com/roy-tong/Askovo) · [Growovo](https://github.com/roy-tong/Growovo) · [Verovo](https://github.com/roy-tong/Verovo) · [bilibili-transcript-pipeline](https://github.com/roy-tong/bilibili-transcript-pipeline) · [deck-scaffold](https://github.com/roy-tong/deck-scaffold) · [deck-humanizer](https://github.com/roy-tong/deck-humanizer) · [iRead](https://github.com/roy-tong/iRead) · [research-to-publish](https://github.com/roy-tong/research-to-publish)

**族内孵化产品**：[Folovo](../01-商业项目/ovo%20family/Folovo/README.md)（内容与文档；CLI/MCP/Skill；v0.8.0，原 Topicovo）

旧名称到当前产品的机器可读映射见 [`legacy-names.json`](legacy-names.json)。已归档留档：[x-ops-automation](https://github.com/roy-tong/x-ops-automation) 已并入 Growovo；[my-voice 独立仓](https://github.com/roy-tong/my-voice) 已并入本中心 skills/my-voice。

## 四条产品线

### 1. 研究线 —— Askovo（SURE 引擎）为核心

日常研究主力是 **Askovo**（`askovo` CLI / Skill / MCP；SURE 是它内部的证据引擎，不是独立产品，也不是独立仓库）。媒体转写作证据输入；开源/闭源项目研究提供标的库与方法论。iRead 已移出研究线，降级为终端应用的可选信源监测输入（全量跑批资源占用大、链路慢、成本高，按需低频启用）。

| 产品 | 模式 | 输入 → 输出 |
|---|---|---|
| **Askovo**（核心，`01-商业项目/Askovo`，[roy-tong/Askovo](https://github.com/roy-tong/Askovo)） | 项目制深度研究 | 研究问题 → 采集→清洗→打标→信号→审计 → 证据分级报告 + BRD/MRD/PRD 整合层；SURE 在主链内做证据分级与门控 |
| **bilibili-transcript-pipeline**（本中心 01-单环节能力/ 挂载） | 媒体证据转写 | B站视频/本地音视频 → transcript.md（时间戳逐字稿） |
| **开源项目研究对象库**（`03-个人与求职/开源项目库`，本地资产） | GitHub 开源/闭源标的研究 | 五层框架（L0 雷达→L1 初筛→L2 实质核查→L3 机会映射→L4 记分卡）→ 125 条案例宽表（开源 105 + 闭源经营者 20，95% 数据直采标注）+ 方法论全景报告 |

接线契约：
- **bilibili → Askovo**：本地访谈录音走 `transcribe` 产出逐字稿，按 Askovo / SURE 的 interview runbook 消化为纪要，`source_family: interview` 入证据台账（已接线）。
- **Askovo → report-html**：`06-report` 的 md 用 `01-单环节能力/report-html` 合并成单文件 HTML 交付（`build_report_html.py -i <报告目录> -o <项目名>-总览.html`）。
- **Askovo → research-to-publish**：证据分级报告作为终端应用的来源快照导入（`ingest case`），进入内容生产。
- **项目库 → 内容线**：案例的「为什么值得研究 / 机会与内容角度」字段直接成为内容选题素材（开源热度主线的底座）；库可增量更新（`数据/` 加 JSON 后跑 `生成宽表.py`）。
- **项目库方法论 → 经营自己**：方法论蒸馏为 github-project-ops skill（见第 4 节），经营自有仓库走 `mkt github audit|inbox|reply` 执行段。

### 2. 终端应用 —— 内容×运营全链路

一个应用产品覆盖「研究 → 文章 → 公众号/小红书交付 → 账号运营」，主体是 research-to-publish（全链路入口与数据枢纽，生态位总表见其 README「全链路生态位」）：

- **research-to-publish**（主体，[roy-tong/research-to-publish](https://github.com/roy-tong/research-to-publish)）：来源快照 → 稿件 → my-voice 审稿 gate → review → 三平台交付包 + 发布回执（零依赖 CLI + skill）
- 输入端：Askovo（SURE 引擎）的证据分级报告（`ingest case`）、bilibili 逐字稿、本地项目文本；iRead 周报作可选信源监测输入（见研究线注记）
- 运营端：**Growovo**（[roy-tong/Growovo](https://github.com/roy-tong/Growovo)，旧名 marketing-ops-automation）：交付包与文章链接进发布队列，在授权与平台边界内执行并记录账本；CLI / MCP / Skill 三形态。无人值守当前只承诺 Email，其他渠道状态以 Growovo 平台矩阵为准
- 内容与文档端（孵化中）：**Folovo**（[README](../01-商业项目/ovo%20family/Folovo/README.md)）：关键词 → 多源信号 → 选题/证据/文档与成稿；CLI/MCP/Skill，纯标准库，无定时任务
- 发布出口：[roy-tong.github.io](https://github.com/roy-tong/roy-tong.github.io)（博客 + llms.txt 只读 agent 索引）

### 3. 材料线 —— 交付物生产 + 审稿 gate

- **deck-scaffold**：仅维护存量 HTML deck 工程，不用于新 deck；新代码型 deck 默认 Slidev，GUI/可编辑交付优先 Presenton，统一生成路由见 `skills/my-voice/references/deck-production.md`
- **pptx-deck-toolkit**：python-pptx 直排（内容契约 + 几何审计器，python-pptx直排谱系 deck 的工程化）
- **deck-humanizer**（skill）：deck/PPT/BP 文案去 AI 味去机翻味
- **report-html**：项目文档 → 单文件 HTML（工作区"一个项目一个 HTML"约定的标准生成器）
- **审稿 gate（两道，所有对外输出必过）**：
  1. **my-voice 表达底线**：去机翻 / 去AI味 / 去自造词（skill 见第 4 节，唯一源本中心 skills/my-voice）；
  2. **对标质量审核**（文章类）：改稿前先读对标博主语料找语感 → 六病因诊断 + 七条改法（选词造句层）→ 深度配方（六层厚度，3000–5000 字结构）→ 对标画像阈值质检（我/千字、保险词/千字、套话归零；脚本实测校准）。对标语料、诊断规则与质检脚本资产在本地 `内容管线工作台/对标语料-20261011/`。
  顺序：build 后先过 my-voice，再过对标审核，然后人 review（终端应用生产流程已内嵌，见 r2p README 真实生产段）；事实与数字两道 gate 都不动。

### 4. 组件与小工具清单

第一方 skill（本中心 `skills/` 实体，canonical 唯一源）：

| skill | 用途 |
|---|---|
| my-voice | 默认表达 + 商业演示设计系统 + 对外输出审稿 gate（三去底线，见材料线） |
| warm-email-outreach | 1:1 邮件外联（千人千面、先拉近距离再谈正事） |
| expert-review-outreach | 求评式外联（Raju 模式，请目标人物评审仓库/规格） |
| b2b-account-mapping | B2B 触达前的目标解析与换人协议 |

第一方管线（本中心 `01-单环节能力/` 实体）：

| 管线 | 用途 |
|---|---|
| report-html | 多 md → 单文件 HTML 报告（文档树导航+搜索，纯标准库） |
| pptx-deck-toolkit | python-pptx 直排契约 + 几何审计器 |
| chatgpt-deepseek-workflow | 双模型协作 agent：ChatGPT（网页版，浏览器驱动）出方案与评审，DeepSeek 编码落地，零 API key |
| document-processing | docx 联系表 / contact sheet 生成脚本 |
| ui-automation | macOS 键鼠模拟小工具（cliclick / Hammerspoon 维护入口，旧 Swift 源码留档） |

挂载副本（产品仓库为上游，本中心只做挂载，更新走仓库发版后重新挂载）：
`skills/`: bilibili-transcript、deck-humanizer、iread、folovo · `01-单环节能力/`: bilibili-transcript-pipeline、deck-scaffold

SURE 不再单列：它已并入 [Askovo](https://github.com/roy-tong/Askovo)（`skills/askovo/scripts/sure_engine.py`），由 `askovo` skill 统一承载；本中心原先指向 `用户需求研究` 的 `user-demand-research` 链接已删除。

跨仓 skill（正本不在此，备忘）：github-project-ops（开源/闭源项目经营方法论，正本 `~/.agents/skills/github-project-ops/`，发行副本在 Growovo 仓库 `skills/`，改正本后需同步）

第三方 skill（不在本仓库分发）：khazix-writer、impeccable、shuorenhua（上游 MrGeDiao）

## 各端接入方式

克隆本仓库到任意固定位置（下称 `$TC`），然后：

| 端 | 接入方式 |
|---|---|
| Claude Code / ZCode 等 | `ln -s $TC/skills/<name> ~/.agents/skills/<name>`（或各端等价 skill 目录） |
| codex | `ln -s $TC/skills/<name> ~/.codex/skills/<name>`；skill 目录内如果引用了绝对路径，克隆后按需改指 |
| dsh / 自建 harness | 安装组合包 `dsh-plugin/`：`dsh plugin --profile desktop add "$TC/dsh-plugin"`；装好后获得 10 个 skill + 4 个 `tc_*` 工具，不必再手动挂符号链接（详见 `dsh-plugin/README.md`） |

本地实际挂载状态（示例）：ZCode 端可见 skill 由各产品仓库/本中心各自安装；旧 `~/Documents/AI app/工具中心` 链接已失效，逐步收敛到本中心或产品仓库。
dsh 端已安装 `dsh-plugin/` 组合包：注册本中心 10 个 skill + 4 个 `tc_*` 工具；SURE 能力通过产品侧的 `askovo` skill 提供，不再单列 `user-demand-research`。

## 维护纪律

1. skill 和管线只有这里一份实体；任何端不再复制，只挂链接
2. 产品仓库内的 skill（Askovo/SURE、iRead、bilibili）以仓库为上游，本中心只做挂载；更新走仓库发版后重新挂载/刷新
3. 新工具先落 `01-单环节能力/`，验证稳定后再决定是否独立成 GitHub 仓库

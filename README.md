# 工具中心（agent-tool-center）

第一方 skill、管线和工具产品的唯一存放点。所有 agent 端（ZCode / codex / dsh / 其他）通过稳定路径引用这里的资产，不再各自维护副本。

本仓库收录**第一方且未单独建仓**的资产；已有独立仓库的产品和第三方 skill 不在本仓库内（见下表"外部链接"列）。

## 目录

```
├── skills/          原子 skill（第一方实体 / 产品仓库挂载 / 第三方）
├── 01-单环节能力/        单一处理环节的可执行工具
├── 02-多能力组件/        多个环节编排成的组件
└── 03-场景解决方案/      端到端场景方案
```

> 2026-12-02：内容生产线的实体已迁至 `03-个人思考/内容创作/内容生产线/`（HTML 内容工作台与运行数据）；本中心不再保留兼容软链，launchd 与 skill 指针已改指新路径。

**外部产品仓库**：[Askovo](https://github.com/roy-tong/Askovo) · [Growovo](https://github.com/roy-tong/Growovo) · [Verovo](https://github.com/roy-tong/Verovo) · [bilibili-transcript-pipeline](https://github.com/roy-tong/bilibili-transcript-pipeline) · [deck-scaffold](https://github.com/roy-tong/deck-scaffold) · [deck-humanizer](https://github.com/roy-tong/deck-humanizer) · [iRead](https://github.com/roy-tong/iRead) · [research-to-publish](https://github.com/roy-tong/research-to-publish)

**族内产品**：[Folovo](../01-商业项目/ovo%20family/Folovo/README.md)（内容与文档；CLI/MCP/Skill；v1.6.4，原 Topicovo）

旧名称到当前产品的机器可读映射见 [`legacy-names.json`](legacy-names.json)。已归档留档：[x-ops-automation](https://github.com/roy-tong/x-ops-automation) 已并入 Growovo；**My Voice**（语言与写作，[入口](skills/my-voice/SKILL.md)）与 **My Taste**（视觉与设计，[入口](skills/my-taste/SKILL.md)）已拆分为两个独立版本化 skill，[原独立仓](https://github.com/roy-tong/my-voice)保留历史版本。

## 四条产品线

### 1. 研究线 —— Askovo（SURE 引擎）为核心

日常研究主力是 **Askovo**（`askovo` CLI / Skill / MCP；SURE 是它内部的证据引擎，不是独立产品，也不是独立仓库）。媒体转写作证据输入；开源/闭源项目研究提供标的库与方法论。iRead 已移出研究线，降级为终端应用的可选信源监测输入（全量跑批资源占用大、链路慢、成本高，按需低频启用）。

| 产品 | 模式 | 输入 → 输出 |
|---|---|---|
| **Askovo**（核心，`01-商业项目/ovo family/Askovo`，[roy-tong/Askovo](https://github.com/roy-tong/Askovo)） | 项目制深度研究 | 研究问题 → 采集→清洗→打标→信号→审计 → 证据分级报告 + BRD/MRD/PRD 整合层；SURE 在主链内做证据分级与门控 |
| **bilibili-transcript-pipeline**（本中心 01-单环节能力/ 挂载） | 媒体证据转写 | B站视频/本地音视频 → transcript.md（时间戳逐字稿） |
| **开源项目研究对象库**（`03-个人思考/开源项目库`，本地资产） | GitHub 开源/闭源标的研究 | 五层框架（L0 雷达→L1 初筛→L2 实质核查→L3 机会映射→L4 记分卡）→ 810 条开源项目 + 20 条闭源经营者宽表 + 方法论全景报告 |

接线契约：
- **bilibili → Askovo**：本地访谈录音走 `transcribe` 产出逐字稿，按 Askovo / SURE 的 interview runbook 消化为纪要，`source_family: interview` 入证据台账（已接线）。
- **Askovo → report-html**：`06-report` 的 md 用 `01-单环节能力/report-html` 合并成单文件 HTML 交付（`build_report_html.py -i <报告目录> -o <项目名>-总览.html`）。
- **Askovo → research-to-publish**：证据分级报告作为终端应用的来源快照导入（`ingest case`），进入内容生产。
- **项目库 → 内容线**：案例的「为什么值得研究 / 机会与内容角度」字段直接成为内容选题素材（开源热度主线的底座）；库可增量更新（`数据/` 加 JSON 后跑 `生成宽表.py`）。
- **项目库方法论 → 经营自己**：方法论蒸馏为 github-project-ops skill（见第 4 节），经营自有仓库走 `mkt github audit|inbox|reply` 执行段。

### 2. 终端应用 —— 内容×运营全链路

一个应用产品覆盖「研究 → 文章 → 公众号/小红书交付 → 账号运营」，主体是 research-to-publish（全链路入口与数据枢纽，生态位总表见其 README「全链路生态位」）：

- **research-to-publish**（主体，[roy-tong/research-to-publish](https://github.com/roy-tong/research-to-publish)）：来源快照 → 稿件 → my-taste 审稿 gate → review → 三平台交付包 + 发布回执（零依赖 CLI + skill）
- 输入端：Askovo（SURE 引擎）的证据分级报告（`ingest case`）、bilibili 逐字稿、本地项目文本；iRead 周报作可选信源监测输入（见研究线注记）
- 运营端：**Growovo**（[roy-tong/Growovo](https://github.com/roy-tong/Growovo)，旧名 marketing-ops-automation）：交付包与文章链接进发布队列，在授权与平台边界内执行并记录账本；CLI / MCP / Skill 三形态。无人值守当前只承诺 Email，其他渠道状态以 Growovo 平台矩阵为准
- 内容与文档端（孵化中）：**Folovo**（[README](../01-商业项目/ovo%20family/Folovo/README.md)）：关键词 → 多源信号 → 选题/证据/文档与成稿；CLI/MCP/Skill，纯标准库，无定时任务
- 发布出口：[roy-tong.github.io](https://github.com/roy-tong/roy-tong.github.io)（博客 + llms.txt 只读 agent 索引）

### 3. 材料线 —— 交付物生产 + 审稿 gate

- **deck-scaffold**：仅维护存量 HTML deck 工程，不用于新 deck；新代码型 deck 默认 Slidev，GUI/可编辑交付优先 Presenton，统一生成路由见 `skills/my-taste/references/deck-production.md`
- **pptx-deck-toolkit**：python-pptx 直排（内容契约 + 几何审计器，python-pptx直排谱系 deck 的工程化）
- **deck-humanizer**（skill）：deck/PPT/BP 文案去 AI 味去机翻味
- **report-html**：项目文档 → 单文件 HTML（工作区"一个项目一个 HTML"约定的标准生成器）
- **审稿 gate（两道，所有对外输出必过）**：
  1. **my-taste 表达底线**：去机翻 / 去AI味 / 去自造词（skill 见第 4 节，唯一源本中心 skills/my-taste）；
  2. **对标质量审核**（文章类）：改稿前先读对标博主语料找语感 → 六病因诊断 + 七条改法（选词造句层）→ 深度配方（六层厚度，3000–5000 字结构）→ 对标画像阈值质检（我/千字、保险词/千字、套话归零；脚本实测校准）。对标语料、诊断规则与质检脚本资产在本地 `内容管线工作台/对标语料-20261011/`。
  顺序：build 后先过 my-taste，再过对标审核，然后人 review（终端应用生产流程已内嵌，见 r2p README 真实生产段）；事实与数字两道 gate 都不动。

### 4. 组件与小工具清单

第一方 skill（本中心 `skills/` 实体，canonical 唯一源）：

| skill | 用途 |
|---|---|
| my-voice | 语言表达、写作风格、语气与对外审稿底线（`voice_profile`、`writing_engine`，独立版本 `3.3.0`，模块版本均为 `2.3.0`） |
| my-taste | 视觉审美、色彩、版式、设计 tokens 与演示创意方向（包版本 `1.1.1`；`creative_direction`、`document_renderer` 两个模块版本均为 `1.0.0`） |
| product-ux-ui | 产品 UE/UI 设计、R01–R10 做减法、任务流走查、静态/浏览器渲染探针、渲染前后 diff 与个人设计偏好 |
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
| file-snapshot | 工作区文件快照与增量对比（SHA-256 清单，换机时生成待复制/待删除清单） |

产品仓库直连（不在本中心复制或建软链）：
- bilibili-transcript：`01-单环节能力/bilibili-transcript-pipeline/skills/bilibili-transcript`
- iread：`03-场景解决方案/iRead/代码仓库/iRead/skills/iread`
- folovo：`../../01-商业项目/ovo family/Folovo/skills/folovo`
- deck-humanizer：本中心 `skills/deck-humanizer` 实体；deck-scaffold 在 `01-单环节能力/`

SURE 不再单列：它已并入 [Askovo](https://github.com/roy-tong/Askovo)（`skills/askovo/scripts/sure_engine.py`），由 `askovo` skill 统一承载；本中心原先指向 `用户需求研究` 的 `user-demand-research` 链接已删除。

跨仓 skill（正本不在此，备忘）：github-project-ops（开源/闭源项目经营方法论，正本 `~/.agents/skills/github-project-ops/`，发行副本在 Growovo 仓库 `skills/`，改正本后需同步）

第三方 skill（不在本仓库分发）：khazix-writer、impeccable、shuorenhua（上游 MrGeDiao）

## 各端接入方式

克隆本仓库到任意固定位置（下称 `$TC`），然后：

| 端 | 接入方式 |
|---|---|
| macOS / Linux 开发态 | `python3 scripts/sync_skills.py --target-dir ~/.agents/skills --mode auto`（优先目录软链；无软链权限自动回退复制），或沿用 `ln -s $TC/skills/<name> ~/.agents/skills/<name>` |
| Windows / Docker / Fork / 跨盘环境 | `python scripts/sync_skills.py --target-dir %USERPROFILE%\.agents\skills --mode copy`（无需管理员软链权限；同盘场景可用 `--mode hardlink`）。`--target-dir` 可重复传入，一次同步 `~/.agents/skills` 与 `~/.codex/skills` |
| 一致性自检（只读） | `python3 scripts/sync_skills.py --target-dir ~/.agents/skills --check`：逐文件 SHA-256 比对正本与挂载端，软链与受管副本同样校验；清单仅校验用 `--verify-manifest` |
| dsh / 自建 harness | 安装组合包 `dsh-plugin/`：`dsh plugin --profile desktop add "$TC/dsh-plugin"`；装好后自动扫描 `skills/` 并注册 4 个 `tc_*` 工具，不必再手动挂符号链接（详见 `dsh-plugin/README.md`） |

本地实际挂载状态（示例）：ZCode 端可见 skill 由各产品仓库/本中心各自安装；旧失效链接逐步收敛到本中心或产品仓库。
dsh 端已安装 `dsh-plugin/` 组合包：自动发现 `skills/`（含独立拆分的 `my-voice` 与 `my-taste`）并注册 4 个 `tc_*` 工具；SURE 能力通过产品侧的 `askovo` skill 提供，不再单列 `user-demand-research`。

## 维护纪律

1. skill 和管线只有这里一份实体；默认挂链接。Windows 非管理员、Docker、跨盘或外部 Fork 无法使用符号链接时，只允许通过 `scripts/sync_skills.py` 按 `skill-mounts.json` 生成带 SHA-256 回执的受管副本并定期 `--check` 防漂移，禁止手工拷贝散养副本
2. 产品仓库内的 skill（Askovo/SURE、iRead、bilibili）以仓库为上游，本中心只做挂载；更新走仓库发版后重新挂载/刷新
3. 新工具先落 `01-单环节能力/`，验证稳定后再决定是否独立成 GitHub 仓库

## 架构收敛台账（2026-12-10）

族内统一为三层，禁止再按产品各写一套底层：

1. **纵向产品层**：Askovo / Growovo / Verovo / Folovo / Vidovo 只保留各自领域状态机与业务逻辑，产品之间零 import，交接只走 `ovo-lab/contracts/family-schemas.json` 登记的 JSON Schema。
2. **横向共享层 `ovo-lab/`**：`ovo_acceptance`（验收、错误语义、通知 outbox、proof 打包、adaptive strategy）、`ovo_content`（文档 IR、平台规则、版式/语言审查）、`ovo_runtime`（浏览器与只读采集）、`ovo_eval`（研发期盲评）、`ovo_telemetry`（遥测）。共享层不反向依赖任何产品。
3. **用户外置资产层**：`my-taste`、账号配额、feeds 与浏览器 profiles 只做声明式配置，不携带可执行渲染代码。

归档与替代期：

- `research-to-publish`、`report-html`、`pptx-deck-toolkit`、`deck-humanizer` 进入归档/替代期：新内容交付默认走 Folovo 的 `folovo.compiled-document/1` 与 `folovo/renderers/`；`my-taste` 只保留口吻、Design Tokens 与视觉参考，渲染器由 `ovo_content.slide_renderer` 提供。
- Growovo 的 `content_ops / voice / editorial_review` 冻结，不再扩写；新内容生产通过 `ovo.content-artifact/1` 消费 Folovo 已批准稿件。
- Verovo 的 `lab/` 与 `benchmark/` 只留在源码检出，不进入生产 wheel；`verovo conformance` 在缺少 Lab 包时明确报“not available in this install”。

四条防扩散红线（写入 `ovo family/AGENTS.md` 与族级 CI）：

1. **零私人路径**：源码禁止 `/Users/`、`05-工具中心`、`03-个人思考`、`AI 工作台` 等本机绝对路径；缺失时返回 `missing`，不静默降级。
2. **零跨仓整文件拷贝**：同一模块全家族只留一份正本；产品侧只允许薄代理，由 `test_architecture_guards.py` 阻断整文件复制。
3. **零跨产品直接 import**：产品之间只通过登记过的契约 JSON 交接，禁止 `from askovo` / `from growovo` / `from verovo` 之类的直接依赖。
4. **单文件体积与工具面预算**：新文件超过 1,500 行或单产品 MCP 工具超过 15 个即报红；Folovo 已收敛到 12 个高层工具。

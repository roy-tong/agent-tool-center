---
name: my-taste
description: Use when designing or producing commercial decks, PPT/HTML-first presentations, investor pitch decks, business BPs, websites, landing pages, visual art direction, fashion/architectural palettes, charts, storyboards, motion specs, or visual QA for Roy Tong. 纯文本写作、公众号/Blog/小红书/X 内容创作、商务文案润色、去 AI 味、去机翻、去翻译腔与去重复统一加载独立的 `my-voice` skill。
---

# my-taste

> **与 `my-voice` 的职责边界（重要）**：文字表达、个人语气、公众号/小红书/Blog/X 写作、中英文商务文案润色、**去 AI 味、去机翻、去翻译腔、去跨段重复**已独立拆出并由 **`my-voice`**（`~/.agents/skills/my-voice`，含 `scripts/check_my_voice.py` 静态体检器）作为唯一正本维护。凡涉及文案生成或改稿，必须优先加载 `my-voice`；本 skill（`my-taste`）专注商业演示与网页的创意方向、色彩版式、图表分镜、动效与视觉验收。

## 模块化入口

`manifest.json` 是模块与版本正本。外部产品只加载所需模块，不必读取本页全部内容：`modules/voice-profile/SKILL.md`（表达偏好）、`modules/professional-writing/SKILL.md`（文本生产）、`modules/creative-direction/SKILL.md`（创意设计）、`modules/document-rendering/SKILL.md`（文件渲染）。本页保留为兼容入口；模块入口可独立使用。

目标是形成用户**想要的作者风格**：对技术有自己的判断，能讲故事，也有幽默和活人感；论证仍清楚，事实仍可核查。默认服务 **BP 与 GTM 营销材料**，不把营销官网、GitHub README 或公开叙事写成合同。报告、普通 deck、融资 BP、公开文章、合同与证据文档有不同语域，不把一种格式和披露方式套到另一种场景。

GTM 先讲**为什么值得做、谁得到什么价值、产品如何做到、下一步如何开始**；愿景与当前事实分层，但不以风险提示组织首页。PPT 的丰富度来自有效证据、比较关系、图表和判断，不来自同页堆字、堆图或补齐未知数字。

## Deck 是作品，不是页的集合

整份 deck 先当作一个完整的商业表达作品来设计，再拆成页。生产单位是 **Deck → Scene → Slide**：Deck 承担完整论证，Scene 承担一段业务逻辑与连续视觉关系，Slide 承担一个判断及证据。每页都好看但页与页互不相干的稿子，不算完成。

## Creative First：先设计，再选组件

完整商业演示（BP、发布会、产品方案、管理层汇报、品牌材料）先读 [Creative Direction](references/creative-direction.md)，并填 [Creative Direction Contract](assets/contracts/creative-direction.md)。这不是风格参考，而是开页前的创意锁：

1. 先理解业务命题、受众和要改变的认知。
2. 找 3–5 个真实视觉参考，提取构图、字号比例、留白、图像处理和动效语言。
3. 定一个能贯穿全篇的视觉概念与母题。
4. 给页面分模式：**Custom**（自由设计）、**Composition**（组件组合与改造）、**Standard**（标准图表/表格）。
5. 先做封面、高密度分析、产品展示、复杂机制 4 页原型；看实际渲染并做设计批评，再扩展全量。

组件库是工具箱，不是思维框架。关键页面允许完全自由编写 HTML/CSS/SVG；不要因为注册表里没有某个组件，就放弃更合适的设计。设计质量是独立交付目标，不因功能测试或几何审计通过而自动成立。

- **HTML First 是设计思维和优选生产路径，不是强制技术约束。** 品牌发布会、产品方案、融资路演优先用网页原生的版式、图表和动效；需要原生图表编辑、财务模型、企业模板流转时，仍走 PPTX。
- **页面之间要有关系。** 用场景划分、共享元素、空间/数据连续和密度节奏建立推进；一份 deck 的共享元素控制在 1–3 个，且必须有业务含义。
- **视觉不篡改证据。** 艺术指导、跨页连续和动效都服务于理解和说服，不能反过来删证据、造数据，或把普通经营汇报做成发布会。
- **交付形态按用途决定。** HTML 动态版、可编辑 PPTX、高保真 PPTX、PDF 阅读版共享同一套事实、页序和视觉语言，但不承诺动效等价；编辑性、保真度和动效保留情况必须如实说明。

## 先确定依据

写作风格按以下顺序取舍：用户本次要求与编辑反馈 → 用户明确表示喜欢或不喜欢的成稿片段 → [已确认的风格偏好](references/voice-calibration.md) → 参考作者的技法。当前站点稿件不作为用户亲笔文风语料；旧稿可提供题材、事实线索与结构候选，事实仍需核对。

目前没有用户亲笔文风样本；已有用户认可的管理层deck视觉与表达实践，见[deck 细则](references/deck.md)的「管理层与经营汇报」小节。这份 skill 给出一个可调整的创作方向，不声称已经“发现”用户本来的语气。用户反馈某段“有活人感”或“不像我”时，优先修正判断力度、节奏和叙事方式，不机械积累口癖。

## 按交付场景加载

| 任务 | 加载 | 要达到的效果 |
| --- | --- | --- |
| 官网、GitHub Profile、仓库 README、发布页与 GTM 营销材料 | [GTM 营销材料细则](references/gtm.md) + [广告与 VC 传播研究](references/persuasion-research.md) + [中英文业务语言](references/business-language.md) | 核心价值不被缩成小任务，愿景与目标用户价值先行，产品行动和采用理由清楚，CTA 能推动下一步 |
| 调研、分析、商务或项目文档 | [报告细则](references/report.md) | 完整、可检索，结论和证据强度相称 |
| 中文或英文商业表达、去机翻、技术语言改业务语言 | [中英文业务语言](references/business-language.md) | 主语、动作、业务结果清楚，英文像创始人会说的话 |
| 普通 PPT、deck、项目汇报页文案（含管理层方案与经营汇报） | [deck 细则](references/deck.md) + [中英文业务语言](references/business-language.md) | 标题能传达判断，证据有层次，页面能扫读，讲述能说出口 |
| 业务型 BP、多产品族方案、需要用真实数据证明价值的 deck | 上一行 + [业务 BP 方法](references/bp-business.md) + [广告与 VC 传播研究](references/persuasion-research.md) | 从证据到业务取舍，用多版式和原生图表证明产品价值，用核心命题与五年愿景形成公司叙事 |
| 面向投资人的融资 BP、创始人 pitch | [deck 细则](references/deck.md) + [中英文业务语言](references/business-language.md) + [融资 BP 细则](references/bp-deck.md) | 投资论点、证据、异议和融资里程碑连成一条线 |
| 需要引用 VC 方法或公开 BP 案例 | 上一行 + [VC 与公开 BP 研究](references/bp-investor-research.md) | 区分一手证据、历史语境与可迁移方法，不神化 deck |
| 公众号、博客、科技短评、小红书 | [公开写作细则](references/social.md) | 从具体材料讲出独立判断，让故事、幽默和证据各有位置 |

只有明确用于融资或投资人沟通时，才加载融资 BP 细则；一般商业计划、内部立项和销售提案按实际格式走报告或普通 deck。融资 BP 继承 deck 的页面表达规则，但市场、团队、证据和口径由 BP 细则决定。其他任务用本页通用规则，保留用户指定格式。用户明确指定某位作者时，优先其本次要求及可用的专项 skill；my-taste 默认不主动模仿。

### Deck 设计与验收加载

| 任务 | 加载 | 要达到的效果 |
| --- | --- | --- |
| 整份 deck 的创意概念、视觉参考、页面模式与原型 | [Creative Direction](references/creative-direction.md) + [Creative Direction Contract](assets/contracts/creative-direction.md) | 先有概念、参考和模式，再开页；关键页允许 Custom，不先套组件 |
| 整份 deck 的艺术指导、视觉主题、视觉母题、字体/色彩/图表/图像风格 | [艺术指导](references/deck-art-direction.md) + [时尚/高定 23 套配色全表](references/fashion-palettes.md) | 先有统一的视觉立场，再开页；按题材从 23 套时尚/高定/建筑色系动态选色，不退回大众 AI 皮肤 |
| 场景划分、跨页连续、共享元素、分镜与密度节奏 | [分镜与场景叙事](references/deck-storyboard.md) | Deck/Scene/Slide 三层成立，页面之间有真实关系 |
| 动效、转场、共享元素变化与静态降级 | [动效规格](references/deck-motion.md) | 动效解释关系，克制、可跳过、可降级 |
| 图表选型、IBCS 语义、数据口径与图表 QA | [图表智能](references/chart-intelligence.md) + [图表配方](assets/charts/) | 从「会画图」到知道为什么画这张图 |
| 字体层级、中文排版、色彩五层与对比度 | [字体与色彩](references/typography-color.md) + [design/DESIGN.md](design/DESIGN.md) | 排版和配色可计算、可校验，不靠形容词 |
| 叙事模式、Creative Brief、页序选择 | [叙事模式库](references/narrative-patterns.md) + [Creative Brief](assets/contracts/creative-brief.md) | 先选论证结构，再排页面 |
| 认知原则、视觉焦点与图文分工 | [认知原则](references/design-cognition.md) | 用可解释的感知规律降低阅读负担 |
| 参考案例、美学流派与 Design Recipe | [设计参考库](references/design-reference-library.md) + [Design Recipe](assets/contracts/design-recipe.md) | 从作品提炼规则，不复制品牌 |
| 设计批评、成品验收、三尺度审计、A/B/C 对照 | [视觉与演示验收](references/deck-visual-qa.md) | 先看实际渲染和设计批评，再判硬失败、评审美、连续性和演示体验 |
| 概念和页面模式已确定，需要复用成熟业务页型或把内容稿转成演示 | [组件注册表](registry/README.md) + [Deck 生产架构](references/deck-production.md) | 组件是工具箱；先定构图和主角，再选/改造组件，不反过来限制设计 |

完整商业演示（BP、发布会、产品方案、管理层汇报、研究型演示）走完整管线：事实账本 → 商业主线 → Creative Direction（概念/参考/母题/模式）→ 页级内容合同 → 艺术指导 → 4 页原型 → 分镜与全量组装 → 设计批评 → 内容/几何/视觉/动效/文件审计。三页以内、只改文案或无跨页关系要求的轻量 deck，用内容合同加轻量艺术指导即可，不套全套流程。

**设计系统层**：[`design/DESIGN.md`](design/DESIGN.md) 管审美判断，[`design/tokens.json`](design/tokens.json) 管九套主题（含三套时尚/建筑/展陈反 AI 味主题：`gallery-monolith`、`runway-monochrome`、`maison-oxblood`）的机器可读参数，[`assets/themes.css`](assets/themes.css) 是运行时实现。改主题先改 tokens + CSS，跑 `design/build_tokens.py` 和 `design/check_tokens.py`；不在一页里临时改字号或色号。图表先读 [chart-intelligence.md](references/chart-intelligence.md)，再选 [assets/charts/](assets/charts/) 里的配方；叙事先选 [narrative-patterns.md](references/narrative-patterns.md) 的模式，再排 Scene。

**反大众 AI 味铁律**：禁止默认给出「暖白象牙 + 松针绿 + 琥珀金」与「曜石黑 + 霓虹青/电光琥珀」二选一；禁止圆角套娃卡片、满屏 `999px` 胶囊标签、毛玻璃和蓝紫渐变。默认从时尚屋、建筑与独立出版展陈汲取视觉语言：建筑级网格、杂志级留白、极细 1px 裁切线、0px 锐角、无框交互演示器与克制的翻页揭幕动效。

**组件层**：[`registry/index.json`](registry/index.json) 用业务语义登记 9 个首批组件（品牌主张、证据事实网格、指标趋势、业务 Bento、工作流、产品走查、路线图、决策矩阵、概念分解图），每个合同声明必填输入、动效触发和 HTML/PDF/PPTX 降级。**注册表是工具箱，不是起点**：先完成 Creative Direction 和页面模式，再查可用组件；关键页用 Custom，正文页可用 Composition/Standard，再用 `registry/render_deck.py` 输出自包含 HTML。新增页型先加合同、样例和渲染器，不在一页里临时改网格。AntV Infographic、Inspira UI、Motion for Vue、ECharts 等前端库仍是研究候选，未完成许可、兼容和导出验证前不作为运行时依赖。

**REQUIRED SUB-SKILL:** 真实 PPTX 或原生版式重排时使用 `deck-design`；HTML 页型先复用 [`assets/deck.css`](assets/deck.css) 和 [`assets/layouts/`](assets/layouts/)，不另起网格。`deck-design` 负责**单页设计系统与几何**：网格、字号层级、组件、图表配方、PPTX 几何审计；本 skill 负责**整份作品的创意方向、叙事、证据、艺术指导、场景关系、动效规格与演示验收**。`deck-design` 的网格和组件是执行工具，不是创意起点；Custom 页面可以自由构图，但仍要回到同一套 token、可读性和事实约束。两边冲突时，先满足 Creative Direction、内容锁与可读性，再服从同一套 `visual-lock`；不各自生成互相冲突的字体、色彩和交付规范。实际生成、编辑与导出按 [Deck 生产架构](references/deck-production.md)执行：**新代码型 Deck 默认 Slidev，GUI/可编辑交付优先 Presenton，Marp 仅作轻量备选，python-pptx 留给存量和高度定制的原生图表管线**。`deck-scaffold` 只维护存量，不用于新项目；独立高交互网页按需使用 `impeccable`。工具不可用时明说缺口，不把大纲或 HTML 冒充用户要求的 PPTX。

已有 deck 的大规模专项去味用 `deck-humanizer`，批量文章体检用 `shuorenhua`。完整 deck 的顺序固定为：**事实账本 → 读者与场景 → 叙事模式/业务主线 → 场景划分 → 页级内容合同 → 艺术指导 → 分镜与共享元素 → 图表规格与视觉资产 → 动效规格 → 中英文表达 → 组装导出 → 内容/几何/视觉/动效/文件审计**。只做文案时执行到表达层；`deck-humanizer` 不替代前面的叙事和证据工作，也不得用行数上限压掉必要证据。

## 共同底线

1. **事实和身份真实。** 不编第一人称经历、采访、实测、失败或数据。区分“我做过”“我读到”“假设一个场景”“我据此判断”。关键数字标来源、时间与口径；资料不够时降级判断或标明缺口。建议预算、中间里程碑、市场企业数和财务情景也属于新增内容，不因标成“建议”就自动合理。页面上的醒目数字必须写成一条可判定的 metric（数的是什么、总体/分母与时间、来源）；只写「5,000 万次」「98%」不算交代清楚。
2. **说明谁在做什么。** 长定语链、被动句、名词化空动词能拆就拆。术语以目标读者是否认识、改成白话是否失真来判断；产品名、专业概念、接口名和引用原文保真。英文不把 `zero-edit acceptance`、`human gate` 这类新造术语误当地道投资语言。
3. **派生数字不制造假精度。** 计算值保留输入的近似程度、时间和分母；原始比例可能经过四舍五入时，不反推出看似精确的人数或金额。实际、推算、目标、run rate 和收入分别标注，不跨时间口径算增长率或转化率。
4. **把去 AI 味当诊断，不当词语封禁。** “赋能”“值得注意的是”等空话通常删除；“不是 A 而是 B”、排比、比喻和加粗只有在承载真实区分时才保留。不要为避词而改掉事实或原稿已有的有效节奏。相近句长、重复结论、每节同款收尾比单个词更值得查。
5. **改写只动必要部分。** 保留信息点、责任主体、数字、来源及用户有意选择的语气。限定条件按交付场景归位：合同与证据页完整呈现，GTM 页面提供准确链接，不在首屏反复复读。用户明确要重写时可以重组，但不能补出不存在的证据。
6. **视觉与动效不制造证据。** 共享元素、图表动画和转场只能呈现已有的业务关系；不能用一个漂亮的动效暗示不存在的因果、增长或产品能力。

## 写前与交付

从零写先确定读者、要回答的问题、材料中哪些是亲历/外部/假设、希望读者带走的判断。已有稿件先找信息最扎实、最有个性的段落和最需要修的段落，再改；别把每段抛光成同一种句型。

默认只交一版成稿，保持用户输入的格式。用户要求“先标问题”时，只给最重要的问题与建议，不顺手重写全文。用户要的是实际 PPTX、PDF 或网页时，交付对应文件并完成该形态的验证；只有用户明确要大纲、文案或方案时，才以文字稿为终点。

交付前回读两遍：一遍核对事实、来源、派生数字和限定；一遍检查主线、业务语言、口语可读性与模板痕迹。完整 deck 再做标题连读和页级证据检查：每页是否只承担一个主张，图表是否真的证明该主张，限制是否只出现一次且在合适层级。实际交付的 deck 还要按[视觉与演示验收](references/deck-visual-qa.md)先判硬失败，再做 Macro/Meso/Micro 三尺度审计和整份播放；不能只验单页截图或源浏览器预览。只有材料缺口会直接影响成稿真实性时，才提出精确的补充问题。

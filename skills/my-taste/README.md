# My Taste

个人表达与商业演示设计 skill，用于 Claude Code / ZCode 等 agent（兼容 [Agent Skills](https://code.claude.com/docs/en/skills) 规范：目录 + SKILL.md + 按需加载的 references）。

管官网与 GTM 营销材料（含 GitHub Profile、仓库 README、发布页）、报告、普通 deck（含管理层汇报）、业务 BP、融资 BP、Web 原生商业演示设计和公开写作的从零创作与常规改写。通用底线、场景路由和输出合同以 [SKILL.md](SKILL.md) 为唯一正本，本 README 只做安装与结构导航。

## 当前版本

当前工作区模块版本为 2.7.0。更名前的发行记录见 [`my-voice-v2.7.0`](https://github.com/roy-tong/agent-tool-center/releases/tag/my-voice-v2.7.0)。

| 模块清单、独立版本与输入输出合同 | [manifest.json](manifest.json) | 2.7.0；四模块独立加载 |
| 表达、写作、创意与渲染模块入口 | [modules/](modules/) | 现行；无需加载聚合 SKILL |
| 材料 | 文件 | 状态 |
| --- | --- | --- |
| 通用底线、场景路由与交付合同 | [SKILL.md](SKILL.md) | 现行 |
| 页级内容合同、场景层、密度与图表 | [references/deck.md](references/deck.md) | 现行 |
| 创意概念、视觉参考、页面模式、4 页原型与设计批评 | [references/creative-direction.md](references/creative-direction.md) | 现行；先于组件与艺术指导 |
| 整份 deck 的艺术指导、六套主题与视觉母题 | [references/deck-art-direction.md](references/deck-art-direction.md) | 现行 |
| 场景划分、共享元素、分镜与密度节奏 | [references/deck-storyboard.md](references/deck-storyboard.md) | 现行 |
| 动效配方、共享元素转场与静态降级 | [references/deck-motion.md](references/deck-motion.md) | 现行 |
| 图表选型、IBCS 语义、数据口径与图表 QA | [references/chart-intelligence.md](references/chart-intelligence.md) | 现行 |
| 字体层级、中文排版、色彩五层与对比度 | [references/typography-color.md](references/typography-color.md) | 现行 |
| 叙事模式、Creative Brief 与页序选择 | [references/narrative-patterns.md](references/narrative-patterns.md) | 现行 |
| 认知原则、视觉焦点与图文分工 | [references/design-cognition.md](references/design-cognition.md) | 现行 |
| 参考案例、美学流派与 Design Recipe | [references/design-reference-library.md](references/design-reference-library.md) | 现行 |
| deck 验收、100 分评分、偏好基准与 A/B/C | [references/deck-visual-qa.md](references/deck-visual-qa.md) | 现行 |
| 八阶段生产、五份设计合同与多格式导出 | [references/deck-production.md](references/deck-production.md) | 现行，工具能力核对日期 2026-11-30 |
| 中英文业务语言与双语示例 | [references/business-language.md](references/business-language.md) | 现行 |
| 官网、GitHub Profile、仓库 README 与 GTM 叙事 | [references/gtm.md](references/gtm.md) | 现行 |
| 广告与 VC 传播研究、slogan 与信息屋 | [references/persuasion-research.md](references/persuasion-research.md) | 现行，研究核对日期 2026-11-23 |
| 融资叙事、投资论点与异议驱动页序 | [references/bp-deck.md](references/bp-deck.md) | 现行 |
| VC 官方建议与公开 BP 案例研究 | [references/bp-investor-research.md](references/bp-investor-research.md) | 现行，研究核对日期 2026-11-22 |
| 业务型 BP 证据链与多版式 | [references/bp-business.md](references/bp-business.md) | 现行 |
| 设计判断、机器可读 token 与校验 | [design/](design/) | 现行；`DESIGN.md` 手工对齐 Google 规范，未跑官方 CLI |
| 9 个业务组件、组件合同、画廊与 deck brief 渲染 | [registry/](registry/) | 现行；首批 9 个，AntV / Inspira / Motion / ECharts 未集成 |
| 六套主题、10 个页型、6 个图表页型、动效与合同 | [assets/](assets/) | 现行，示例内容不可直接交付 |
| 历史版本与旧 release notes | `90-历史版本/` | 留档，不作为当前规则 |

## 场景与细则

| 场景 | 主细则 | 继承 |
| --- | --- | --- |
| 官网、GitHub 首页、仓库 README 与 GTM | [references/gtm.md](references/gtm.md) | persuasion-research.md + business-language.md |
| 报告 | [references/report.md](references/report.md) | — |
| 中英文商业表达 / 去机翻 | [references/business-language.md](references/business-language.md) | SKILL.md |
| deck（普通 + 管理层 / 经营汇报） | [references/deck.md](references/deck.md) | business-language.md |
| 整份 deck 的创意概念、参考、页面模式与原型 | [references/creative-direction.md](references/creative-direction.md) | deck.md + assets/contracts/creative-direction.md |
| deck 的整体视觉立场与主题 | [references/deck-art-direction.md](references/deck-art-direction.md) | deck.md + design/tokens.json |
| 场景划分、共享元素与分镜 | [references/deck-storyboard.md](references/deck-storyboard.md) | deck.md + deck-art-direction.md |
| 动效与共享元素转场 | [references/deck-motion.md](references/deck-motion.md) | deck-storyboard.md |
| 图表选型、IBCS 语义与图表 QA | [references/chart-intelligence.md](references/chart-intelligence.md) | deck.md + assets/charts/ |
| 字体、中文排版、色彩与对比度 | [references/typography-color.md](references/typography-color.md) | design/DESIGN.md + design/tokens.json |
| 叙事模式与 Creative Brief | [references/narrative-patterns.md](references/narrative-patterns.md) | deck.md + assets/contracts/creative-brief.md |
| 认知原则与阅读负担 | [references/design-cognition.md](references/design-cognition.md) | deck.md + deck-visual-qa.md |
| 参考案例、美学流派与 Design Recipe | [references/design-reference-library.md](references/design-reference-library.md) | deck-art-direction.md + assets/contracts/design-recipe.md |
| 设计判断、token 生成与校验 | [design/](design/) | assets/themes.css |
| deck 验收、评分与对照实验 | [references/deck-visual-qa.md](references/deck-visual-qa.md) | 全部 deck 细则 |
| 实际 PPTX/PDF/HTML 生产 | [references/deck-production.md](references/deck-production.md) | deck.md + deck-design + assets/ |
| 业务型 BP / 多产品族方案 | [references/bp-business.md](references/bp-business.md) | deck.md + business-language.md |
| 融资 BP / VC pitch | [references/bp-deck.md](references/bp-deck.md) | deck.md + business-language.md |
| VC 方法与公开 BP 案例 | [references/bp-investor-research.md](references/bp-investor-research.md) | 融资任务按需加载 |
| 自媒体 | [references/social.md](references/social.md) | — |

叠加与加载顺序见 SKILL.md 的路由表；各细则开头也写明了自己继承谁。

实际 PPTX 或版式重排必须同时使用 `deck-design`，生成与导出按 [Deck 生产架构](references/deck-production.md)：新代码型 Deck 默认 Slidev，GUI/可编辑交付优先 Presenton，Marp 为轻量备选，python-pptx 留给存量与高度定制原生图表。`deck-scaffold` 只维护存量，不用于新项目。完整顺序是：事实账本 → 场景与主线 → 叙事模式 → 页级内容合同 → 艺术指导 → 分镜/共享元素 → 图表规格与视觉资产 → 动效规格 → Slidev/Presenton/静态 HTML → 内容/几何/视觉/动效审计 → 多格式 parity。业务页型先查 [registry/](registry/)，用 9 个组件按合同装配；基础页型用 [assets/](assets/) 的六套主题、10 个页型和 6 个图表页型起稿；`assets/render.py` 出 PNG/PDF 并跑几何审计，`design/check_tokens.py` 校验 token 与对比度。`deck-humanizer` 只负责专项文案去味，不替代叙事、证据或设计。

当前没有经过用户确认的亲笔文风样本。[已确认偏好与校准方法](references/voice-calibration.md)把王小波式独立思考、故事与幽默，以及半佛仙人、葬AI带来的“活人感”放在中心。其他科技作者的[可迁移技法](references/creator-techniques.md)按选题调用。用户对具体成稿的反馈优先于这份初版画像。

## 安装

my-taste 收录在 [agent-tool-center](https://github.com/roy-tong/agent-tool-center)（第一方 skill 仓库）的 `skills/my-taste/`。克隆一份稳定位置的仓库，再把 skill 软链到用户级目录：

```bash
git clone --depth 1 https://github.com/roy-tong/agent-tool-center.git ~/tools/agent-tool-center
mkdir -p ~/.agents/skills ~/.codex/skills
ln -s ~/tools/agent-tool-center/skills/my-taste ~/.agents/skills/my-taste
ln -s ~/tools/agent-tool-center/skills/my-taste ~/.codex/skills/my-taste
```

通用 agent 使用 `~/.agents/skills/my-taste`，Codex 使用 `~/.codex/skills/my-taste`。Folovo 可设置 `FOLOVO_MYTASTE_HOME`，共享层可设置 `OVO_MYTASTE_HOME` 或 `MYTASTE_HOME`，值为包含 `manifest.json` 的目录。已保存的旧清单和演示稿可继续读取，新导出使用 `my-taste.*` 契约。

## 文件结构

```
my-taste/
├── SKILL.md              # 通用底线 + 模式路由 + 输出合同（正本）
├── design/
│   ├── DESIGN.md         # 默认主题的设计判断；YAML front matter + 固定 section
│   ├── tokens.json       # 六套主题的机器可读 token（DTCG 风格）
│   ├── build_tokens.py   # 从 themes.css 生成 tokens.json
│   ├── check_tokens.py   # token 一致性 + WCAG 对比度校验
│   └── README.md         # 单一事实源、用法与新增主题流程
├── references/
│   ├── report.md         # 报告模式细则
│   ├── business-language.md # 中英文业务语言、伪 VC 腔清理与双语示例
│   ├── deck.md           # 页级内容合同、Deck→Scene→Slide、密度与图表
│   ├── creative-direction.md # 创意概念、视觉参考、页面模式、原型与设计批评
│   ├── deck-art-direction.md # 艺术指导、六套主题、视觉母题、美学流派
│   ├── deck-storyboard.md # 场景划分、共享元素、连续性手法与分镜表
│   ├── deck-motion.md    # 动效配方、共享元素转场、降级与 Motion Spec
│   ├── chart-intelligence.md # 图表选型、IBCS 语义、数据口径与 QA
│   ├── typography-color.md # 字体层级、中文排版、色彩五层与对比度
│   ├── narrative-patterns.md # 9 种叙事模式、选择与 Creative Brief
│   ├── design-cognition.md # 认知负荷、格式塔、双编码与多媒体学习
│   ├── design-reference-library.md # 机构、平台、美学流派与拆解方法
│   ├── deck-visual-qa.md # 设计批评、硬失败、三尺度、偏好基准、A/B/C
│   ├── deck-production.md # 创意/原型检查、五份合同、多格式导出与审计顺序
│   ├── bp-business.md    # 业务型 BP：证据链、事实标签、页型、生产流程与交付门禁
│   ├── bp-deck.md        # 融资 BP：投资论点、异议、页序、市场、团队与口径
│   ├── bp-investor-research.md # VC 一手建议与公开 BP 案例的可迁移方法
│   ├── gtm.md            # 官网/README/GTM：愿景、目标价值、采用理由与披露分工
│   ├── persuasion-research.md # 4A 广告方法与 VC 叙事、信息屋与 slogan 候选
│   ├── social.md         # 自媒体写作与平台变形
│   ├── voice-calibration.md # 已确认偏好、未知项与校准方式
│   └── creator-techniques.md # 参考作者的技法与适用条件
├── registry/
│   ├── index.json        # 9 个组件的机器可读合同
│   ├── sample-data.json  # 明确标注占位的样例数据
│   ├── components.py     # stdlib 渲染函数
│   ├── components.css    # 组件样式，只使用主题 token
│   ├── render_deck.py    # deck brief → 自包含 HTML
│   ├── registry.py       # list / show / build / validate / render
│   ├── gallery.html      # 生成的主题画廊
│   └── examples/         # 5 页示例 deck 与 brief
└── assets/
    ├── themes.css        # 6 套主题 token + 语义/IBCS 色
    ├── deck.css          # 1600×900 画布、网格、L1–L5 组件
    ├── deck.js           # 主题切换 + 几何审计
    ├── motion.css        # 动效配方参考实现
    ├── motion.js         # reveal / stagger / chart grow / flow reveal
    ├── layouts/          # 10 个页面页型
    ├── charts/           # 6 个商业图表页型 + charts.css
    ├── contracts/        # Creative Direction / Art Direction / Creative / Scene / Asset / Motion / Chart / Recipe / Preference
    ├── preview.html      # 10 个页型的主题预览
    ├── qa-scorecard.md   # 100 分评分表
    ├── render.py         # Chrome PNG/PDF + 几何审计
    └── README.md         # 资产用法与边界
```

## 致谢

风格整合参考了这些公开的 skill 与写作样本：

- [khazix-skills](https://github.com/KKKKhazix/khazix-skills)（数字生命卡兹克的公众号写作 skill）
- [shuorenhua](https://github.com/MrGeDiao/shuorenhua)（中文优先的去 AI 味改写 skill）
- [葬AI](https://funeralai.cc/articles)、[半佛仙人授权文章](https://www.woshipm.com/ai/6351355.html)、[歸藏](https://www.guizang.ai)、[宝玉的分享](https://baoyu.io)、[Simon Willison](https://simonwillison.net/)

## License

[MIT](LICENSE)

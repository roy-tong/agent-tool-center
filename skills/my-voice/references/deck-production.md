# Deck 生产架构：设计合同 + 成熟生成器 + 三尺度审计

用于实际 PPTX、PDF、HTML deck 的生成、编辑、导出与验收。文案、事实与叙事由 `my-voice` 负责；整份作品的视觉立场、场景关系和动效规格由本 skill 的 [艺术指导](deck-art-direction.md)、[分镜](deck-storyboard.md)、[动效](deck-motion.md) 决定；单页网格、组件和几何由 `deck-design` 执行。研究核对日期：2026-11-30。

## 一、默认架构

```text
my-voice：事实账本、商业主线、页级内容合同
        ↓
content-lock：读者、场景、逐页主张、证据、来源、限制
        ↓
art direction + visual-lock：主题、母题、字体、色彩、图表、图像、动效强度
        ↓
scene plan + asset manifest + motion spec：场景关系、共享元素、资产、转场
        ↓
Slidev / Presenton / 静态 HTML / python-pptx：组装、编辑、导出
        ↓
pptx-deck-toolkit / render.py：内容、几何、渲染与动效审计
        ↓
实际 PPTX/PDF/HTML：整份播放、跨格式 parity、文件回读
```

保留内容锁、视觉锁和审计器，不为新项目扩展自建 Vite/React 工具栏、本地存储和浏览器导出脚本。`deck-design` 在 my-voice 工作流中执行 `visual-lock`；需要跑它的旧 python-pptx 路径时，只用于存量或高度定制场景。

## 二、八阶段 + 创意/原型前置检查

| Stage | 做什么 | 产物 | 通过条件 |
| --- | --- | --- | --- |
| 01 Understanding | 核对材料、受众、决策目标、已知事实 | 事实账本 | 关键数字有来源/时间/口径；缺口已列 |
| 02 Narrative | 主线、场景划分、页级合同 | **Content Lock** | 标题连读能复述论证；每页一个主张 |
| 02b Creative Direction | 概念、视觉参考、母题、页面模式、原型计划 | **Creative Direction Contract** | 一句话概念；3–5 个真实参考；至少 1 个 Custom；4 页原型计划 |
| 03 Art Direction | 主题、母题、字体、色彩、图表、图像、动效强度 | **Visual Lock** | 一句话说清母题；三个禁止项；token 可执行 |
| 03b Prototype | 封面、高密度分析、产品展示、复杂机制 4 页 | 原型渲染图 + 批评记录 | 4 页实际渲染通过；问题有修改方向 |
| 04 Storyboard | 场景顺序、页间关系、共享元素、密度节奏 | **Scene Plan** | 每场 2–4 页；相邻页关系明确；共享元素有静态降级 |
| 05 Assets | 图表、产品图、截图、架构图、流程图、视频 | **Asset Manifest** | 同一产品/数据/架构跨页一致；概念图已标注 |
| 06 Motion | 配方、触发、时长、缓动、降级 | **Motion Spec** | 每个动效有用途和静态降级；可跳过 |
| 07 Assembly | 按统一组件和 token 组装 | deck 源文件 + 导出件 | 未绕开合同临时改样式 |
| 08 Review | 硬失败、Macro/Meso/Micro、跨格式 | QA 记录 | 无硬失败；达到评分线；文件可回读 |

轻量 deck（3 页以内、只改文案、无跨页关系）可以只走 01/02/03/07/08；完整商业演示（BP、发布会、产品方案、管理层汇报、研究型演示）走完整阶段，并先过 02b/03b 的创意与原型检查。不要给三页汇报套发布会流程，也不要给对外 BP 省掉分镜、原型和设计批评。

## 三、五份设计合同

| 合同 | 负责 | 锁定什么 | 什么时候必须重锁 |
| --- | --- | --- | --- |
| `content-lock` | 叙事与证据 | 读者、场景、逐页主张、事实、数字、来源、限制、备注 | 主张、数字、页序、结论变化 |
| `visual-lock` | 艺术指导 | 主题、母题、字体、色彩、网格、组件、图表、图像、导出目标 | 换主题、换字体/色板、换图表家族 |
| `scene-plan` | 分镜 | 场景顺序、页间关系、共享元素、密度、转场类型 | 加/删场景、改共享元素身份、改页序 |
| `asset-manifest` | 视觉资产 | 资产 ID、类型、来源、版本、真实/概念、使用页、约束 | 换产品图、换数据源、改版本 |
| `motion-spec` | 动效 | 共享元素状态、触发、时长、缓动、静态降级 | 改转场、改触发方式、改导出格式 |

模板与示例在 [`assets/contracts/`](../assets/contracts/)：`creative-direction.md`、`art-direction-brief.md`、`scene-plan.yaml`、`asset-manifest.yaml`、`motion-spec.yaml`、`chart-spec.yaml`、`creative-brief.md`、`design-recipe.md`、`preference-record.yaml`。

Creative Brief 在 Content Lock 前锁定「要改变什么认知」；**Creative Direction 在 Content Lock 前锁定概念、参考、母题和页面模式**；Chart Spec 在 Asset Manifest 前锁定图表关系、数据口径和角色编码。三者是专项合同，不替代五份主合同。完整商业演示必须填 Creative Direction；轻量 deck 可只填概念、参考和模式。

### 三种页面生产模式

| 模式 | 怎么生产 | 适用 | 边界 |
| --- | --- | --- | --- |
| **Custom** | 自由写 HTML/CSS/SVG；可不使用注册表组件 | 封面、品牌宣言、核心命题、产品主视觉、关键机制 | 遵守事实、来源、可读性；不得为了效果造数据 |
| **Composition** | 用注册表组件组合，并深度改布局、字号、图像和图表 | 业务逻辑、产品方案、流程、对比、商业模式 | 至少改变一次构图或层级，不能只换文案 |
| **Standard** | 稳定图表、表格、附录、财务明细 | 财务、经营数据、详细参数、附录 | 准确、清晰、可编辑优先；不强行艺术化 |

完整商业演示至少 1 个 Custom、1 个 Composition；Standard 不超过 40%。**不要从组件开始**：先定视觉主角和构图，再决定用不用组件。

### `content-lock`

每页至少保留：读者问题、唯一主张、证据角色、密度、必须出现的事实/数字/时间/分母/来源、实际/推算/目标标签、主图与辅助模块、最重要限制、讲者备注和可能追问、禁止出现的内容和已淘汰口径。

改内容先改锁，再改 Slidev Markdown、Presenton 项目、静态 HTML 或 python-pptx 内容源；不在导出的 PPTX 上临时改一处而忘了正本。

### `visual-lock`

固定画布、主题、字体与回退、网格、字号层级、色彩 token、页型与组件、图表样式、来源/页脚、实际与目标的视觉区分、导出目标是保真还是可编辑、禁止组件和 PowerPoint 无等价物的效果。视觉锁不能让文字低于可读下限，也不能把必要证据删掉来适配模板。

### `scene-plan`

场景 ID、目的、进入问题、落地结论、页序、每页 assertion、密度、主视觉、共享元素、相邻页关系、转场类型。完整字段和示例见 [deck-storyboard.md](deck-storyboard.md)。

### `asset-manifest`

每个资产记录：

```yaml
id: product.hero.global
type: render            # photo | render | screenshot | chart | diagram | video | icon
source: 内部渲染          # 真实来源，不写「AI 生成」就完事
version: v3
file: assets/product-hero-v3.png
truth: concept          # real | render | screenshot | concept | generated
shared_element: product.hero
used_on: [cover, product_overview, product_detail]
constraints: 同一产品、同一光源、45° 视角、深色背景
```

`truth` 决定图注和披露方式：`real/render/screenshot` 可以按真实素材使用；`concept/generated` 必须标注概念图，不能冒充实拍、实测或客户现场。同一 `shared_element` 的所有资产必须满足同一组约束。

### `motion-spec`

共享元素、状态、位置/尺寸、触发、时长、缓动、静态降级。完整示例见 [deck-motion.md](deck-motion.md)。

## 四、工具路由

| 场景 | 默认选择 | 能交付什么 | 关键边界 |
| --- | --- | --- | --- |
| 新代码型 Deck、需要版本管理与组件复用 | **Slidev** | HTML、PDF、PNG、图片型 PPTX、可编辑 PPTX；CLI 支持 `pptx-editable` | 图片型 PPTX 最忠实但文字不可选；可编辑模式会重建形状，部分元素栅格化或整页回退，必须检查 |
| 动态数据图表、图形状态变换 | **ECharts / Vega-Lite** | HTML 图表、交互、数据形态过渡；Vega-Lite 可做声明式中间层 | 数据与图形分离；静态最终态必须存在；不混用多套图表语言 |
| 跨页连续叙事专项 | **Slidev + View Transitions**；**reveal.js Auto-Animate** 对照 | 共享元素转场、跨页状态变化 | Slidev 仍是主生产链；reveal.js 只做专项验证，不长期维护两套完整引擎 |
| 原生可编辑 PPTX 图表 | **PptxGenJS / python-pptx** | 原生图表、形状、逐对象编辑 | 不用截图冒充可编辑图表；导出后核对图表值与类别 |
| 普通用户需要 GUI、模板、拖拽编辑或可编辑 PPTX | **Presenton** | 桌面/Docker、模板、AI/API、编辑、可编辑 PPTX/PDF | AI 生成不等于事实正确或设计合格；仍须经过内容锁、事实核验和实际导出审计 |
| 本机无 Node、只需高保真观看或 PDF | **静态 HTML + [`assets/render.py`](../assets/render.py)** | 浏览器演示、逐页 PNG、PDF | 不是完整动画引擎；共享元素转场按 [deck-motion.md](deck-motion.md) 的参考实现或降级；需要可编辑 PPTX 时改走 Slidev/Presenton |
| 业务页型选择与组合、已批准内容稿转演示 | **my-voice 组件注册表**（[`registry/`](../registry/)） | 9 个 1600×900 业务组件、deck brief → 自包含 HTML | 不是 Slidev；动效是参考实现；组件按合同声明 PPTX 降级；外部前端库未集成 |
| 简单 Markdown 演示、轻量转换 | **Marp**（备选） | MIT；Markdown → HTML/PDF/PPTX/图片 | `--pptx-editable` 是实验特性，需浏览器和 LibreOffice；还原度较低且不支持讲者备注，不作为高保真融资 BP 默认 |
| 存量 python-pptx 项目、复杂原生图表或明确需要逐对象控制 | **deck-design + python-pptx** | 原生可编辑 PPTX、既有图表和构建函数 | 不再为了复制旧工程而新建自有 UI；仍执行同一套合同和审计 |
| 存量 `deck-scaffold` 项目维护 | **仅兼容** | 维护既有工程与交付 | 不用于新 Deck，不继续扩展自有工具栏、本地存储、浏览器导出脚本 |
| 独立高交互网页或特殊 HTML 展示 | `impeccable`（按需） | 网页视觉与交互 | 不把它当默认 PPT 生产器；PPT 导出和审计仍走上述路由 |

`presentations:pptx` 等文件工具按环境用于读取、转换和渲染；不可用时报告缺口，不假装调用。工具存在不等于已完成验收。

### 静态 HTML 资产的用法

- [`assets/deck.css`](../assets/deck.css) + [`assets/themes.css`](../assets/themes.css)：1600×900 画布、12 列网格、字号层级、页脚/来源、L1–L5 页型组件、六套主题 token。
- [`design/DESIGN.md`](../design/DESIGN.md) + [`design/tokens.json`](../design/tokens.json)：设计判断与机器可读 token；`design/check_tokens.py` 校验一致性和 WCAG 对比度。
- [`assets/layouts/`](../assets/layouts/)：封面、场景过渡、断言、证据、对比、流程、架构、产品、表格、时间轴 10 个可复制页型；示例数字仅用于版式演示，交付前必须替换。
- [`assets/charts/`](../assets/charts/)：比较、趋势、偏差、分布、关联、瀑布 6 个图表页型；配合 [chart-intelligence.md](chart-intelligence.md) 选型，不直接套图。
- [`assets/motion.css`](../assets/motion.css) + [`assets/motion.js`](../assets/motion.js)：本 skill 动效配方的参考实现，默认显示最终态，`?motion=1` 启用步骤揭示和共享元素状态；支持 reduced-motion 降级。
- [`assets/render.py`](../assets/render.py)：调用本机 Chrome 输出逐页 PNG/PDF；渲染默认带 `?static=1`，导出最终态；`--theme` 切换主题；`--audit` 用 `deck.js` 检查越界、压页脚、字号过小和文本溢出。
- [`registry/`](../registry/)：9 个业务语义组件（品牌主张、证据事实网格、指标趋势、业务 Bento、工作流、产品走查、路线图、决策矩阵、概念分解图）及其输入合同、占位样例、画廊和 `render_deck.py`。`registry.py build/validate/render` 生成与校验；`render_deck.py` 把 deck brief 输出为内联 CSS/JS 的自包含 HTML。首批组件不含外部前端依赖，AntV / Inspira / Motion / ECharts 未集成。

这套资产用于快速起稿、设计验证和 PDF 交付，不替代 Slidev/Presenton 的完整项目能力。要版本管理、组件复用和可编辑 PPTX，仍走成熟框架。

## 五、多格式输出

HTML 转 PPTX 不保留网页动画、CSS、组件和交互。不同格式按用途取舍：

| 交付形态 | 设计目标 | 动效策略 | 必须说明 |
| --- | --- | --- | --- |
| HTML 动态版 | 最大程度保留设计体验 | 完整网页动效及交互 | 浏览器/投影环境；是否需要联网 |
| PPTX 原生可编辑 | 支持修改、协作与企业流转 | 有条件地用原生动画或 Morph；复杂转场静态化 | 哪些元素被栅格化、整页回退、备注/字体情况 |
| PPTX 高保真 | 尽量保留视觉效果 | 静态页面或嵌入必要视频 | 文字不可选、元素不可逐项编辑 |
| PDF 阅读版 | 保证独立阅读 | 完整静态状态 | 无动效；链接和字体已检查 |

不必强求四种形态完全一致，但必须做到**事实一致、页序一致、视觉语言一致、阅读体验符合各自场景**。抽封面、核心证据页、结尾做 parity；任何一处数字或主张不一致都算交付问题。

## 六、导出模式按用途选择

| 用途 | 推荐 | 必须说明与检查 |
| --- | --- | --- |
| 只展示、保持浏览器视觉效果 | PDF / PNG / 图片型 PPTX | 图片型 PPTX 的文字不可选、元素不可逐项编辑，不能写成“原生可编辑” |
| 收件人要改文字、移动框、改颜色 | Slidev `pptx-editable` 或 Presenton 可编辑 PPTX | 重新打开检查文本是否可选、形状是否可编辑、哪些元素被栅格化或整页回退 |
| 需要讲者备注 | 选支持备注的导出路径 | 逐页核对备注是否保留；Marp 实验性可编辑导出明确不支持备注 |
| 含 Mermaid、SVG、canvas、视频、公式、复杂 CSS | 先决定保真还是可编辑 | Slidev 会将 PowerPoint 无等价物的元素留为图片，必要时整页回退；不能承诺全元素原生 |
| 字体跨机器交付 | 安装/提供合规字体或改用通用字体 | `.pptx` 只引用字体名，不嵌入字体；必须检查接收端替换和折行 |

## 七、验收顺序：源预览不能代替成品复核

1. **硬失败检查**：按 [deck-visual-qa.md](deck-visual-qa.md) 先查造假、关键缺失、文件不可用、文字不可读、动效阻断和格式冒充。任何一项直接不通过。
2. **内容校验**：内容锁、事实、页序、数字、来源、待补位和备注完整；禁止项未回潮。
3. **Macro 宏观**：整份实际播放；标题连读、场景落地、密度节奏、共享元素连续性、跳页/后退/重复播放。
4. **Meso 中观**：逐页看主张、主图、层级、焦点和 so what；一页两个主张就退回拆页。
5. **Micro 微观**：字号、对齐、间距、图表标签、单位、来源、页脚；HTML 用 `render.py --audit`，PPTX 用几何审计；主题再跑 `python3 design/check_tokens.py` 检查 token 一致性和对比度。
6. **实际导出与渲染**：生成用户要求的 PPTX/PDF/HTML，记录工具、版本、导出模式和警告；把 PPTX/PDF 再渲染为逐页 PNG，先看 contact sheet，再看关键页原尺寸。
7. **跨格式 parity 与文件回读**：重新打开 PPTX/PDF/HTML，核对页数、备注、图表值、可编辑性、字体和链接；抽三页对比主张、数字、页序和关键视觉。
8. **回归**：任何修改都回到合同或模板源，再执行导出、审计和渲染；不直接修 PNG 或在成品上掩盖问题。

### 后台浏览器验收（WebBridge）

静态 Chrome 截图只能证明单页布局；真实浏览器还要检查窗口缩放、字体加载、脚本报错和整份滚动。需要看用户真实 Chrome 时，用 WebBridge 在后台标签页执行，不反复弹窗开关：

1. 在 deck 目录启动 `python3 -m http.server 8765 --bind 127.0.0.1`。
2. `navigate` 用 `newTab:true` + `group_title` 打开页面；同一任务只用一个 `session`。
3. `evaluate` 检查 `document.querySelectorAll('.slide').length`、每页 1600×900、`document.body.dataset.deckScale` 和 `document.fonts.status`。
4. `screenshot` 存首屏，`save_as_pdf` 验证打印；`registry/` 的自包含 HTML 会自动把画布缩放到浏览器窗口，打印保持 1:1。
5. 结束用返回的 `workId` 调 `finish_browser_work`；不要 `close_tab` 用户原本就在看的页面。

WebBridge 不可用时退回 `assets/render.py` 的无头 Chrome，并在验收记录里写明用的是哪种方式。

### 为什么两道检查都保留

[Slidev 官方](https://sli.dev/guide/exporting.html)明确说明：可编辑 PPTX 是在浏览器中测量后重建为 PowerPoint 形状；PowerPoint 的文本测量与浏览器不同，长段落可能换成不同行数，字体也需要接收端安装。几何审计能系统发现对象问题，真实 PNG 能发现字体、折行和渲染差异；二者互补，缺一都不能宣布验收完成。

## 八、官方依据

- [Slidev Exporting](https://sli.dev/guide/exporting.html)：PDF、PPTX、PNG、Markdown；浏览器导出器与 CLI；图片型 PPTX；`pptx-editable` 的形状重建、元素回退、字体与文本测量边界。
- [Slidev Animations](https://sli.dev/guide/animations.html)：`v-click`、`v-motion`、`transition: view-transition` 与 `view-transition-name`；跨页共享元素转场的官方路径。
- [View Transitions API (MDN)](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API)：浏览器端同文档状态转场；不支持时需要静态降级。
- [Google DESIGN.md](https://github.com/google-labs-code/design.md)：YAML front matter + 固定 section 的 Agent 设计描述格式；本 skill 的 `design/DESIGN.md` 手工对齐，未跑官方 CLI。
- [FT Visual Vocabulary](https://github.com/Financial-Times/chart-doctor)：按数据关系选图的新闻图表规范；本 skill 的 `chart-intelligence.md` 借其关系分类。
- [IBCS Standards](https://www.ibcs.com/standards/)：商业与财务数据的统一语义参考；本 skill 只借鉴编码原则，不声称认证。
- [ECharts](https://echarts.apache.org/) / [Vega-Lite](https://vega.github.io/vega-lite/)：动态图表与声明式图表规格；用于 HTML 数据演示，不替代原生 PPTX 图表。
- [reveal.js Auto-Animate](https://revealjs.com/auto-animate/)：HTML 演示的跨页元素匹配；作为 Slidev 的对照候选，不作为第二套默认引擎。
- [Marp CLI](https://github.com/marp-team/marp-cli)：MIT、Markdown 转换、HTML/PDF/PPTX/图片；`--pptx-editable` 的实验状态、依赖、还原度和备注限制。
- [Presenton](https://github.com/presenton/presenton)：Apache-2.0、桌面/Docker、模板、AI/API、编辑、可编辑 PPTX/PDF。

这些官方能力说明只用于选择工具，不代替对本机版本和实际产物的核验。版本不可用时如实报告，不静默换工具或降低交付要求。

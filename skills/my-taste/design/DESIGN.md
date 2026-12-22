---
name: my-taste — Executive Editorial
description: Default business and fashion-editorial presentation design system for my-taste. Nine themes (6 business + 3 fashion/architectural monograph) are mirrored in design/tokens.json and assets/themes.css.
version: alpha
colors:
  primary: "#17251D"
  secondary: "#44544A"
  text-muted: "#636F65"
  tertiary: "#1E4A36"
  neutral: "#F6F2E9"
  surface: "#FBF8F1"
  surface-2: "#EDE6D8"
  border: "#D8D0BF"
  on-tertiary: "#F6F2E9"
  accent-soft: "#DCE7DF"
  cover: "#132A20"
  cover-text: "#F6F2E9"
  data-actual: "#1E4A36"
  data-budget: "#636F65"
  data-forecast: "#A67C3D"
  data-prior: "#5A6A7A"
  success: "#2F6B4A"
  warning: "#8A5A16"
  danger: "#A63D2E"
  info: "#3D6478"
typography:
  display:
    fontFamily: "PingFang SC"
    fontSize: 88px
    fontWeight: 700
    lineHeight: 1.04
    letterSpacing: -0.01em
  headline:
    fontFamily: "PingFang SC"
    fontSize: 46px
    fontWeight: 700
    lineHeight: 1.16
    letterSpacing: 0
  subhead:
    fontFamily: "PingFang SC"
    fontSize: 32px
    fontWeight: 700
    lineHeight: 1.25
  lead:
    fontFamily: "PingFang SC"
    fontSize: 23px
    fontWeight: 400
    lineHeight: 1.5
  body:
    fontFamily: "PingFang SC"
    fontSize: 19px
    fontWeight: 400
    lineHeight: 1.6
  label:
    fontFamily: "PingFang SC"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: 0.13em
  source:
    fontFamily: "PingFang SC"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.4
rounded:
  none: 0px
  sm: 2px
  md: 6px
  lg: 10px
spacing:
  slide-x: 88px
  slide-y: 68px
  gutter: 24px
  section: 48px
  stack: 24px
motion:
  fast:
    duration: 200ms
    timingFunction: "cubic-bezier(0.2, 0.7, 0.2, 1)"
  base:
    duration: 300ms
    timingFunction: "cubic-bezier(0.2, 0.7, 0.2, 1)"
  slow:
    duration: 500ms
    timingFunction: "cubic-bezier(0.2, 0.7, 0.2, 1)"
components:
  slide:
    backgroundColor: "{colors.neutral}"
    textColor: "{colors.primary}"
    padding: "68px 88px"
  cover:
    backgroundColor: "{colors.cover}"
    textColor: "{colors.cover-text}"
    padding: "68px 88px"
  takeaway:
    backgroundColor: "{colors.accent-soft}"
    textColor: "{colors.primary}"
    rounded: "{rounded.sm}"
    padding: "12px 20px"
---

## Overview

my-taste 的默认商业演示设计系统：**Executive Editorial**。目标是让管理层、投资人和业务方在 5 秒内抓住判断，并愿意继续看证据。

这套系统不是一套 PPT 模板，而是四个层次的约束：

1. **判断层**：每页一个主张，标题写结论；整份 deck 由 Scene 组织，不是页的集合。
2. **视觉层**：默认奶油白底、深森林绿、暖金和低饱和数据色；深色封面与浅色正文形成层次。
3. **信息层**：图表优先，来源、单位、分母和实际/推算/目标必须可复核。
4. **生产层**：1600×900 画布、12 列网格、L1–L5 密度；HTML / PPTX / PDF 共享同一套 token。

完整九套主题（含三套反 AI 味时尚/建筑/展陈主题：`gallery-monolith`、`runway-monochrome`、`maison-oxblood`）、语义色和 IBCS 对照色在 [`tokens.json`](tokens.json)；运行时实现是 [`../assets/themes.css`](../assets/themes.css)。高定/品牌/对外商业演示优先使用三套时尚与建筑展陈主题，不把「松针绿编辑风 vs 曜石霓虹青暗房」当作默认二选一。

## Colors

五层色彩，不混用：

- **Brand**：`primary` 深墨绿用于正文与标题，`tertiary` 森林绿用于强调，`neutral` 奶油白用于底色。
- **Neutral**：`secondary` 次级文字，`border` 分隔线，`surface` 面板与图表底。
- **Semantic**：`success` / `warning` / `danger` / `info` 只表达状态，不作品牌装饰。
- **Data**：实际值用 `data-actual` 实心；预算用 `data-budget` 描边；预测用 `data-forecast` 虚线；上期用 `data-prior` 弱化。
- **Interaction**：焦点用 `tertiary`；禁用态降低不透明度，不新增色相。

规则：

- 数据色语义固定。同一指标全篇同色；换色必须换图例或换指标。
- 实际、预算、预测、上期不能只靠颜色区分，必须同时有实心/描边/虚线/标签。
- 正文对比度 ≥ 4.5:1，大字号 ≥ 3:1。所有主题运行 `python3 design/check_tokens.py`。
- 不把品牌色当数据色，也不把语义色当分类色。

## Typography

两套排版策略，按页面任务切换：

- **Productive**：高密度分析、经营汇报、财务和技术内容。字号克制、行高稳定、数字等宽，优先信息效率。
- **Expressive**：封面、场景过渡、核心命题、愿景。大字号、强对比、少文字，优先记忆点。

中文规则：

- 标题 600–700 字重；不用 100–300 细体做大标题。
- 中文大标题不照搬英文负字距；默认 0，必要时 `-0.01em`。
- 正文行高 1.5–1.65；每行 28–42 字。
- 数字用 `font-variant-numeric: tabular-nums`；同页数字等宽。
- 字体回退顺序写入 CSS：PingFang SC → Noto Sans SC → Source Han Sans → Microsoft YaHei。
- 英文标题可用 Inter / IBM Plex / Geist；中文正文优先 Noto Sans SC / Source Han Sans。

字号层级见 front matter。现场演示按投影距离校准；低于 14px 的来源和标签必须重新检查可读性。

## Layout

- 画布 1600×900，左右边距 88px，顶部 68px，12 列网格，列间距 24px。
- 页面分三个带：页眉（品牌 + eyebrow）、内容区、来源/页脚。内容不得压来源行。
- L1 品牌与情绪、L2 核心洞察、L3 解释展示、L4 分析决策、L5 详细信息；连续 3 页以上同密度要插入判断页或过渡页。
- 一页一个主张、一个主图；辅助模块必须证明同一主张。
- 留白是组织关系，不是剩余空间；内容区底部不做无意义的大面积空白时，用证据、比较或结论补足，不放大装饰。

## Elevation & Depth

- 默认不使用阴影、发光、玻璃拟态或 3D 层次。
- 层级靠字号、留白、边框、底色的明度差和位置建立。
- 深色封面/章节页与浅色正文形成节奏；不在正文页混用深色卡片。
- 需要强调时优先用 2px 顶边、左侧色条或底色块，不用投影。

## Shapes

- 圆角由主题决定：`gallery-monolith` / `runway-monochrome` / `maison-oxblood` / `Technical` / `Keynote` 均为 `0px` 建筑锐角；`Executive` 2px、`Research` 4px、`Venture` 6px、`Product` 10px。
- 同一份 deck 只用一个圆角级别；不在一页里混用 2px、8px、16px；禁用圆角套娃卡片（圆角卡里套圆角卡）与满屏 `999px` 胶囊标签。
- 卡片是容器，不是论证；默认用 1px 建筑裁切线、分隔线和杂志级留白，不用满屏圆角卡片；交互演示器同样采用无框网格融入版面。
- 图标只用于功能识别，不用作装饰或填空。

## Motion & Micro-interaction

- 动效必须解释空间、因果、状态或层级；删掉不损失理解就删。
- 强度：管理层/研究低；研发/融资中；产品方案中高；发布会高。
- 默认配方：fade、reveal、stagger、focus、chart grow、flow reveal、shared morph、zoom、crossfade、state change。
- 一次只动一个焦点；单步总时长 ≤ 1.2s；缓动统一 `cubic-bezier(0.2, 0.7, 0.2, 1)`。
- 共享元素转场两端必须真实存在，并有静态降级；PPTX 不承诺 Morph 原样保留。
- 尊重 `prefers-reduced-motion`；支持跳页、后退、重复播放；PDF 为最终静态状态。

## Voice & Content Strategy

- 标题是判断句，不是主题名。「市场分析」「产品概述」不合格。
- 一页只承担一个主张；证据、比较、含义、边界各就各位，不重复。
- 图表标题写结论；轴有单位；来源、时间窗、分母、样本限制齐全。
- 实际、推算、目标、示例分开标注；示例数字不进入实际业绩。
- 讲者备注不复读页面，补过渡、解释和最可能追问。
- 业务方读完能复述「谁对谁做什么、怎么赚钱、凭什么成立」。

## Components

页型组件在 [`../assets/layouts/`](../assets/layouts/)：

- **Cover / Section**：L1，深色，封面主张 + 场景编号 + 一句问题。
- **Assertion**：L2，一个大判断 + 一个关键数字 + 一句解释。
- **Evidence**：L4，结论标题 + 主图 + 3 条洞察 + 结论条 + 来源。
- **Comparison**：L4，同一组维度对比三种方案，突出责任边界。
- **Flow / Architecture**：L3，全局链路或分层架构，标出当前放大环节。
- **Product**：L3，产品视觉 + 3 个功能/结果说明 + 结果指标。
- **Table**：L5，精确对照、单位、口径、定义；可密但不可乱。
- **Timeline**：L3，阶段、当前节点、阶段证据与门禁。

图表组件在 [`../assets/charts/`](../assets/charts/)；叙事模式见 [`../references/narrative-patterns.md`](../references/narrative-patterns.md)。

## Do's and Don'ts

**Do**

- 先定 Art Direction Brief 和 Scene Plan，再打开版面。
- 用同一套 token 管理 HTML、PDF 和图表；改主题先改 tokens + CSS，再跑校验。
- 让图表回答一个业务问题；让共享元素承载一个业务对象。
- 用真实产品图、真实截图和可复核数据；概念图明确标注。
- 交付前做硬失败检查、三尺度审计和实际播放。

**Don't**

- 不把「松针绿 + 象牙白 + 琥珀金」或「曜石黑 + 霓虹青/电光琥珀」当默认二选一；不套用蓝紫渐变、暗场径向大光斑。
- 不做「小标题 + 三张圆角卡片」的机械页；不用圆角套娃卡片、满屏胶囊标签、渐变球、玻璃拟态、发光边框。
- 不用 logo 墙、全满分雷达图、无分母增长图、假仪表盘。
- 不把示例数据写成实际业绩；不用概念图冒充实拍。
- 不为动效硬造共享元素；不让动画掩盖布局抖动或内容缺失。
- 不把管理层汇报做成产品发布会，也不把发布会做成财务附录。

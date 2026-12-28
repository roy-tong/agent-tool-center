# 产品视觉系统

## 先继承，再提取

先找项目 tokens、CSS variables、组件库和平台主题。局部任务使用现有值；同一模式至少重复出现后再提取 token，不为一个页面造完整主题。

最低 token 角色：

```text
surface / surface-raised / text / text-muted / border
accent / on-accent / focus
success / warning / danger / info
space-* / font-* / radius-* / shadow-*
```

Brand、Semantic、Data、Interaction 色彩各司其职。品牌色不等于所有按钮和图表的颜色；语义色不做装饰；状态同时用文字或形状表达。

## 信息层级与分组

顺序：内容与任务 → 栅格与对齐 → 间距 → 字号字重 → 分隔线 → 容器 → 装饰。

- 一个视口一个主焦点；同屏主按钮只保留一个。
- 相关项靠近，无关项用间距分开；卡片只表达真实边界或独立操作单元。
- 不套卡片，不用阴影弥补错误层级，不给每段文字加 eyebrow / 编号 / 图标。
- 同一容器的层级只声明一次：1px 细边框或柔和阴影二选一，避免「1px 边框 + 宽模糊阴影」叠成鬼影卡片。
- 编号只用于真实顺序；箭头只用于真实流程或导航。
- 列表左侧色条、胶囊标签、渐变光晕和装饰图标默认删除。

## 字体与排版

产品界面默认可读性优先：

| 角色 | Web 起点 | 说明 |
| --- | --- | --- |
| body | 16px / 1.5 | 高密度后台可用 14px，但需真实可读性检查 |
| label | 14–16px / 1.4 | 不用浅灰小字代替清晰 label |
| title | 20–32px / 1.2–1.35 | 页面标题说任务或对象，不重复导航 |
| helper | 13–14px / 1.45 | 只写新信息，对比度仍需合格 |
| data | 与正文同族 | 数字列 `font-variant-numeric: tabular-nums` |

- 中文字距默认正常，不把英文负字距和全大写规则套到中文。
- 正文字体家族通常一个，最多两个；沿用项目字体与回退链。
- Operate 产品界面优先固定字阶（rem/px，相邻步进约 1.125–1.2），不用营销页的 `clamp()` 流体大标题。
- 长文每行约 45–75 个拉丁字符；中文按容器与字号实测，不把 Deck 的超大字号规则搬进产品 UI。
- 长名称、翻译放大、用户内容、空值都要验证换行与截断，截断后仍能取得完整信息。

## 间距、尺寸与密度

- 沿用现有 4px 或 8px 基数；不在组件里随机写 `13px / 19px / 27px`。
- 高密度来自一致行高与列宽，不来自无限缩小 padding。
- WCAG 2.2 AA 指针目标最低 24×24 CSS px（含例外）；产品默认桌面约 40px、触控约 44px 的舒适目标。
- 图标视觉尺寸小于点击区域；相邻目标保留足够间距。
- 固定媒体比例、操作区和异步容器，避免布局位移。

标准来源：[WCAG 2.2 Target Size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)。

## 对比度与焦点

- 正文和 placeholder 至少 4.5:1；大文本至少 3:1；关键非文本控件和图形至少 3:1。
- 不用颜色单独表达选中、错误、趋势或异常。
- 所有交互元素有清晰 `:focus-visible`，不能用 `outline:none` 后无替代。
- sticky header/footer、弹窗和 drawer 不遮挡焦点。
- 状态通知不只出现在视觉 toast，要有程序可读的 status。

来源：[WCAG 2.2 Contrast Minimum](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)、[Focus Visible](https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html)、[Status Messages](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html)。

## 响应式与内容优先级

- 先决定窄屏保留什么、折叠什么、如何返回，再写 breakpoint。
- 320 CSS px 宽度下无整页横向滚动；表格、地图等二维内容可局部滚动。
- 不把桌面三栏机械压缩成三小栏；按任务顺序堆叠，主行动仍可见。
- 验证软键盘、safe area、横屏、长文本、200%/400% zoom 和字体放大。
- 不禁止用户缩放，不用 `overflow-x:hidden` 掩盖内容丢失。

来源：[WCAG 2.2 Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html)。

## 动效

- Operate 界面动效回答「哪里变了、去了哪里、是否完成」，不承担装饰。
- 微反馈可从 120–240ms 起步，按平台与距离调整；页面进入不逐块 stagger。
- 优先 `transform` / `opacity`，不动画布局属性；过程可中断。
- `prefers-reduced-motion` 下关闭非必要动画并直接显示最终状态。
- 骨架闪烁、自动轮播和循环动效可暂停，且不遮挡任务。

## 视觉验收

至少看三种尺度：

1. **整页**：主任务和唯一主行动是否一眼可辨，哪些模块可删。
2. **组件**：分组、对齐、密度、状态、文案是否一致。
3. **细节**：焦点、对比度、截断、占位、边缘数据和加载位移。

几何无溢出只是底线。还要由真实用户或具名评审判断任务是否顺畅、视觉是否符合产品，不能由生产 Agent 自颁「审美通过」。

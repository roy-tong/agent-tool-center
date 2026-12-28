# R01–R10 减法规则与实现口径

这十条是个人默认产品策略。应用时保留任务必需信息，不用「极简」隐藏高频操作、字段标签、错误原因或撤销入口。

## R01 去掉列表左侧纯装饰的彩色边框

- **删除**：只为「看起来丰富」的 `border-left` / `border-inline-start`、渐变条和图标底色。
- **保留**：表达选中、异常、优先级、分组或进度的标记，但同时给出文字、形状或位置线索。
- **替代**：缩进、间距、对齐、细分隔线或直接文字。
- **验收**：把边框移除后，信息层级与任务没有损失；正常行与异常行不再同样醒目。

依据：[Nielsen：最大化信噪比，减少纯装饰](https://www.nngroup.com/articles/aesthetic-minimalist-design/)。

## R02 删除重复按钮或字段名称的说明文字

- 字段有「邮箱」标签，帮助不再写「请输入邮箱」；需要时写「用于接收登录链接」或 `name@example.com`。
- 按钮有「保存修改」，附近不再重复「点击保存修改按钮以保存修改」。
- `title`、tooltip 和帮助文字必须提供新信息，不复读可见名称。
- placeholder 不替代持久字段标签；错误贴近字段，写问题和修复方法。

**验收**：隐藏帮助文字后，用户仍知道字段是什么；保留的帮助文字补充格式、约束、后果或示例。

依据：[Apple Writing：清楚、简洁、字段错误就近](https://developer.apple.com/design/human-interface-guidelines/writing)。

## R03 默认不在弹窗里再开弹窗

按以下顺序替换：

1. 能原位显示的错误、成功、帮助，放在当前上下文。
2. 少量补充信息用非模态 popover 或展开区。
3. 同一任务的下一步可替换当前弹窗内容，并提供明确返回。
4. 多步、复杂表单和大量内容用独立页面。

模态框只用于必须打断并获得决定的短任务。 destructive action 优先撤销；必须确认时，一次说清对象与后果。

**验收**：只有一层模态；打开时焦点进入，Tab 不离开，Escape 可退出，关闭后焦点回到触发点，背景不可交互。例外必须写明任务理由，不把「组件库支持」当理由。

依据：[USWDS Modal：克制使用、复杂流程独立页面](https://designsystem.digital.gov/components/modal/)、[WAI-ARIA Dialog Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/)。ARIA 描述多层对话框的实现，不等于本产品默认推荐。

## R04 文案说人话，按钮写清结果

使用「动作 + 对象/结果」：

| 模糊 | 明确 |
| --- | --- |
| 确定 | 保存修改 / 邀请成员 / 删除项目 |
| 提交 | 提交审核 / 创建订单 |
| 是 / 否 | 删除草稿 / 保留草稿 |
| 点击这里 | 查看账单详情 |
| 操作失败 | 未能保存。检查网络后重试。 |

- 用目标用户熟悉的词，不用内部表名、状态机、错误码或技术实现。
- 动作名贯穿按钮、标题和反馈：「发布」→「已发布」，不要「发布」→「提交成功」。
- 错误写「发生了什么 + 怎么恢复」，不责怪用户；技术详情可折叠。
- 空状态告诉用户现在能做什么，并给出对应动作。

依据：[Nielsen 十项启发式：用户语言、状态可见、错误恢复](https://www.nngroup.com/articles/ten-usability-heuristics/)、[Apple Writing](https://developer.apple.com/design/human-interface-guidelines/writing)。

## R05 删除与当前操作无关的模块

逐块标记：

- **必需**：完成当前任务不可缺少。
- **条件出现**：只在特定数据、权限、错误或用户请求后出现。
- **删除**：与当前任务无关、重复、只展示系统能力或只填补空白。

每屏一个主任务，一个主行动。高级/低频功能放二级入口；相互依赖、需要反复比较的内容保持在同屏，避免为了少而拆成多步。

**验收**：用户不读无关模块也能完成主任务；没有两个同样醒目的主按钮；删除后没有丢失高频功能。

依据：[Nielsen：渐进披露及其适用边界](https://www.nngroup.com/articles/progressive-disclosure/)。

## R06 醒目标签只留给需要注意或处理的异常

- `正常 / 已完成 / 在线 / 已启用` 默认正文或中性样式。
- 高饱和、实心、加粗 badge 只用于需要立即注意或采取动作的异常、阻塞和未读计数。
- 普通分类用低强调 tag；状态与分类不混用同一视觉语义。
- 不用颜色单独表达状态，保留文字、图标或形状。

**验收**：扫视页面时，最醒目的标签正是最需要处理的对象；没有整列彩色「正常」。

依据：[Atlassian Badge：bold 样式克制使用，只给高重要性内容](https://atlassian.design/components/badge/usage)。「正常状态不用彩色标签」是本 Skill 的更严格个人默认。

## R07 提前给媒体与异步内容留位置

- `<img>` / `<video>` 写 `width` 与 `height`，配合 CSS `width:100%; height:auto`；或用正确的 `aspect-ratio` 容器。
- 异步广告、嵌入、图表和按钮区域预留稳定尺寸；失败时保留占位并给恢复动作。
- 不让加载后的图片把正在点击的按钮推走；不通过隐藏溢出掩盖跳动。
- 首屏关键图与懒加载图分别设置加载优先级，不能为了 CLS 牺牲主图速度。

```html
<img src="chart.png" width="640" height="360" alt="近 30 天活跃趋势" style="width:100%;height:auto">
```

**验收**：慢网与禁用缓存下录制加载，按钮和正文位置稳定；有真实 CLS 数据时报告来源与视口，不编造数值。Web 良好 CLS 参考为 ≤0.1。

依据：[web.dev：图片尺寸、aspect-ratio 与 CLS](https://web.dev/articles/optimize-cls)。

## R08 单主操作的行，整行可点

适用邮件、订单、项目等用户已有「点行打开详情」心智模型的列表。

- 主单元格保留真实 `<a href>` 或 `<button>`，整行点击只是鼠标/触控增强。
- 优先 stretched link 或等效原生方式；不要只给 `<tr>` 加 `onclick`，不要把 `<tr>` 改成 button。
- hover、focus-visible 和指针样式说明可点；键盘仍能到主链接/按钮，焦点不被行容器吞掉。
- 行内出现第二个操作时，确保事件不冒泡触发行主操作，并扩大各目标间距；必要时只让主单元格可点。
- 检查文字选择、复制、屏幕阅读器和触控，不为整行点击制造 nested interactive。

推荐实现配方（列表/卡片项用 stretched link；表格行若遇跨浏览器 `tr { position: relative }` 限制，可改为行内单元格相对定位或主单元格扩展，始终保留真实 `<a>`/`<button>`）：

```css
.row-item { position: relative; }
.row-item .row-primary-link::after { content: ""; position: absolute; inset: 0; }
.row-item .row-secondary-action { position: relative; z-index: 1; }
```

依据：[Australian Government Design System Table：整行点击是增强，必须保留单元格内原生动作](https://design-system.agriculture.gov.au/components/table)、[WCAG 2.2 目标尺寸最低 24×24 CSS px](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)。本 Skill 产品默认目标：桌面约 40px、触控约 44px 高；小于 24×24 CSS px 时还要核对间距、等效操作、行内展示、浏览器默认控件和必要呈现等例外。

## R09 对照成熟应用

- 选同平台、同任务、同信息密度的 2–3 个产品；不同任务的名页面不构成依据。
- 工具可用时优先通过 Mobbin（`search` / `redesign-screen`）或真实访问获取线上界面证据，再填对照卡。
- 比较布局、默认字段、主行动、撤销、反馈、空态和异常，不只截视觉风格。
- 写明「采用哪个模式、为什么、哪里需要按本项目调整」。
- 已有平台强惯例优先于个人偏好；确需自定义时说明用户收益并验证。
- 不把竞品截图、未亲自查看的页面或记忆写成实测。

依据：[Nielsen 十项启发式：一致性与标准](https://www.nngroup.com/articles/ten-usability-heuristics/)。

## R10 同页一套骨架，与内容同构

- 骨架复用最终页面的区域、栅格、行数、图片比例和间距，不另画一套通用灰块。
- 保留标题、导航等非异步内容；按钮、输入框通常不逐个画骨架。
- 同页不混用多套骨架；spinner、progress 只表示另一个明确的操作或进度，不与整页骨架叠加。
- 局部刷新只替换对应区域；加载状态用 `role=status` / 适当 live region 通知，不让动画成为唯一反馈。
- `prefers-reduced-motion` 下停止闪烁，内容最终状态无需动画即可理解。

**验收**：把加载前后截图叠加，主要容器边界一致；内容出现时不推移主按钮；屏幕阅读器能获知加载与完成。

依据：[Carbon Loading：骨架是组件简化版，动作组件通常无需骨架，图片可留白占位](https://www.carbondesignsystem.com/building-blocks/core/patterns/loading)。

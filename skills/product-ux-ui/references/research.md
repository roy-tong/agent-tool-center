# 整合依据与成熟产品对照方法

更新日期：2026-12-28。

## 研发四问

- **宿主能否直接完成**：能写 UI，但缺少稳定的个人减法规则、任务合同和可复查验收。
- **宿主是否已有工具**：`my-taste` 有认知、排版、tokens 与视觉 QA；Folovo 有设计计划、实测、稳定 finding、UNCHECKED 和 diff，但主要面向 Deck。
- **有无成熟实现**：研究了 Anthropic `frontend-design`、Impeccable、Vercel `web-design-guidelines`、UI/UX Pro Max；复用方法，不叠加安装多套互相冲突的审美正本。
- **专业差异化**：用户十条减法原则 + Folovo 证据化验收 + 产品交互状态与可访问性，是本 Skill 的独立组合。

## 外部 Skill 的取舍

| 来源 | 采用 | 不纳入默认 |
| --- | --- | --- |
| Folovo / Resovo | 任务到设计计划、真实渲染、稳定 finding id、机械通过与审美分离、UNCHECKED、两版 diff | Deck 专属分页、叙事和演示规则 |
| `my-taste` | 认知负荷、格式塔、色彩角色、中文排版、三尺度视觉验收 | Deck 的超大字号、展陈母题和页面路线 |
| [Anthropic frontend-design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) | 从题材与真实内容出发、plan→review→build→critique、反模板、UX 文案 | 为追求独特而增加视觉风险；Operate 默认克制 |
| [Impeccable](https://github.com/pbakaus/impeccable) | Operate/Read/Persuade/Experience 模式、窄目标迭代、源码与渲染分层、确定性检测 | 24 命令体系、全局 hook、联网目录和额外运行时 |
| [Vercel web-design-guidelines](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines) | 本地固定规则、`file:line`、Web 技术底线、审查与创作分开 | 未逐条评估的通用偏好；本 Skill 只选有依据且适合当前任务的规则 |
| [UI/UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | 按需检索、真实技术栈检测、tokens、空结果不编造 | 大量风格/配色目录与默认复杂生成流程 |

## 一手规范依据

- [Nielsen：Aesthetic and Minimalist Design](https://www.nngroup.com/articles/aesthetic-minimalist-design/)：必要元素一个不能少，无关元素会削弱关键内容。
- [Nielsen：10 Usability Heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/)：状态、用户语言、撤销、一致性、错误预防与恢复。
- [Nielsen：Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/)：高频保留、低频延迟，同时避免过度拆步。
- [Apple HIG：Writing](https://developer.apple.com/design/human-interface-guidelines/writing)：简洁、动作导向、明确按钮、就地错误与有用空态。
- [USWDS：Modal](https://designsystem.digital.gov/components/modal/)：模态最后使用，复杂流程用独立页面，按钮说清结果。
- [WAI-ARIA APG：Dialog](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/)：焦点进入与返回、Tab 圈定、Escape、语义。
- [Carbon：Loading](https://www.carbondesignsystem.com/building-blocks/core/patterns/loading)：骨架是最终组件的简化版，动作控件通常无需骨架。
- [Australian Government DS：Table](https://design-system.agriculture.gov.au/components/table)：整行点击是增强，保留单元格内原生动作。
- [Atlassian：Badge](https://atlassian.design/components/badge/usage)：高强调 badge 克制使用，语义一致。
- [web.dev：Optimize CLS](https://web.dev/articles/optimize-cls)：图片尺寸、aspect-ratio、动态内容占位与 CLS。
- [WCAG 2.2：Target Size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)、[Contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)、[Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html)、[Focus Visible](https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html)、[Status Messages](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html)。

## 成熟产品对照卡

每个参考只记当前任务需要的信息：

```text
产品与页面：
平台 / 视口：
用户任务：
默认信息与模块：
主操作路径：
撤销与反馈：
加载 / 空 / 错误：
观察来源与日期：
采用的模式：
按本项目调整的部分：
```

可选来源按任务选：Linear / GitHub / Notion（工作台与协作）、Stripe / Shopify Admin（高密度运营与账单）、Figma（复杂工具）、Apple / Material 原生应用（平台流程）。名称只是检索起点；没有实际查看就标为待研究，不写成已观察结论。

## 判断边界

这些规范支持降低认知负担、提高可访问性和保持平台一致性，不直接证明转化率或商业结果。涉及商业成效时需要独立数据；涉及真实用户体验时需要真实任务测试。

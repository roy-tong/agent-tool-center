---
name: my-voice-document-renderer
description: Render approved content and a creative contract into actual HTML, PDF or PPTX with explicit format and QA boundaries.
---

# Document Rendering

只负责把已确认内容与视觉合同变成实际文件，不重新决定事实、叙事或创意。

- 按用途选择 HTML、PDF 或可编辑 PPTX；生成路径读取 `../../references/deck-production.md`。
- 新代码型 Deck 默认 Slidev，GUI/可编辑交付优先 Presenton；静态组件渲染可调用 `../../registry/render_deck.py`。工具不可用时报告缺失，不把大纲冒充成品。
- 设计 token 来自 `../../design/tokens.json` 与 `../../design/DESIGN.md`；Custom 页面允许自由 HTML/CSS/SVG，不受组件注册表限制。
- 交付必须包含渲染清单、来源版本、实际文件和视觉 QA 状态。PPTX/PDF 需要回读对应文件，HTML 需要实际浏览器检查。

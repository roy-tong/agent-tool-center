---
name: my-voice-voice-profile
description: Load only the user's confirmed expression preferences, registers and calibration boundaries for a writing task.
---

# Voice Profile

只负责作者表达偏好，不负责写作、演示设计或文件渲染。

1. 本次要求和编辑反馈优先于历史偏好；只把用户明确认可的样稿与偏好当作校准依据。
2. **全局口吻底线（两域共用）**：去 AI 味、去技术味、沟通口吻自然，不过度书面或端架子。
3. 先按任务领域分流：
   - **日常领域（Blog / 文章 / 公众号 / 随笔 / 观点短评）**：读取 `../../references/voice-calibration.md` 与 `../../references/essay-style-anchor.md`（自然松弛底色 + 王小波式智性幽默/反常识为主调，按题材融入当年明月、史铁生、刘慈欣质地 + 具象白描与短段呼吸）。
   - **工作领域（商务沟通 / Deck / 汇报 / 报告 / 融资 BP / GTM / 产品方案）**：读取 `../../references/voice-calibration.md` 中的工作领域偏好（自然真人对话感 + 用户与投资人视角 + 业务逻辑与未来机会优先 + 不保守、不反复提 gate/门禁/风控），**不套用** `essay-style-anchor.md` 的自嘲或散文换行风格。
4. 未经确认的旧稿不自动成为亲笔文风样本。输出本次任务采用的领域档位、自然度与口吻尺度、视角重点（用户/投资人或读者）、节奏与标点偏好、语言禁忌，以及仍未校准的维度。
5. 不加载创意方向、设计 token、渲染器或完整写作方法；那些属于其他模块。

输入是用户反馈、认可样稿/片段和任务语境；输出是可执行的表达偏好，并明确区分已确认锚点与按任务动态调节项。

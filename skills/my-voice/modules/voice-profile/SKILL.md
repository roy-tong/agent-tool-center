---
name: my-voice-voice-profile
description: Load only the user's confirmed expression preferences, registers and calibration boundaries for a writing task.
---

# Voice Profile

只负责作者表达偏好，不负责写作、演示设计或文件渲染。

1. 本次要求和编辑反馈优先于历史偏好；只把用户明确认可的样稿与片段当作校准依据。
2. 读取 `../../references/voice-calibration.md` 中的已确认偏好、假设与未知边界，以及 `../../references/essay-style-anchor.md` 中的长文基准风格锚点；未经确认的旧稿不自动成为亲笔文风样本。
3. 输出本次任务采用的语域档位（平实自省基准 / 锋芒评论叠加 / 商务专业交付）、语气烈度、段落呼吸与标点尺度、叙事推进倾向、语言禁忌，以及仍未校准的维度。
4. 不加载创意方向、设计 token、渲染器或完整写作方法；那些属于其他模块。

输入是用户反馈、认可样稿/片段和任务语境；输出是可执行的表达偏好，并明确区分已确认锚点与按任务动态调节项。

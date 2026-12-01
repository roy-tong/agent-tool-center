---
name: my-voice-voice-profile
description: Load only the user's confirmed expression preferences, registers and calibration boundaries for a writing task.
---

# Voice Profile

只负责作者表达偏好，不负责写作、演示设计或文件渲染。

1. 本次要求和编辑反馈优先于历史偏好；只把用户明确认可的片段当作校准依据。
2. 读取 `../../references/voice-calibration.md` 中已确认、假设和未知边界；旧稿不自动成为亲笔文风样本。
3. 输出本次任务采用的语气、直接度、叙事倾向、语言和禁忌，以及仍未校准的维度。
4. 不加载创意方向、设计 token、渲染器或完整写作方法；那些属于其他模块。

输入是用户反馈、认可片段和任务语境；输出是可执行的表达偏好，不是“已发现用户天然文风”的结论。

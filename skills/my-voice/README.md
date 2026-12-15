# My Voice (`my-voice`)

独立维护的语言与表达 Skill（`schema: my-voice.modules/1`，`version: 2.9.0`）。

- **职责**：个人表达、语言风格、写作习惯、语气（`voice_profile`, `writing_engine`）；内置长文基准风格锚点（`references/essay-style-anchor.md`）。
- **与 `my-taste` 的分工**：`my-voice` 负责文字和语气，`my-taste` 负责视觉审美、色彩、版式和设计偏好；Folovo 与 OVO Content 按 `module_kind` 分别从 `MYVOICE_HOME` 和 `MYTASTE_HOME` 加载。

## 测试

```bash
python3 -m unittest discover -s tests
```

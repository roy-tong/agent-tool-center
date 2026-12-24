# My Voice (`my-voice`)

独立维护的语言与表达 Skill（`schema: my-voice.modules/1`，`version: 2.11.0`）。

- **职责**：个人表达、语言风格、写作习惯、语气（`voice_profile`, `writing_engine`）；以「去 AI 味、去技术味、自然沟通」为共同底色，分流**工作领域**（用户/投资人视角、业务逻辑、机会与未来可能性优先，去保守与 gate/门禁复读）与**日常领域**（以王小波为主调，借鉴当年明月、史铁生、刘慈欣质地的 Blog/文章/公众号表达基准，与 deck/汇报语域隔离）。
- **与 `my-taste` 的分工**：`my-voice` 负责文字和语气，`my-taste` 负责视觉审美、色彩、版式和设计偏好；Folovo 与 OVO Content 按 `module_kind` 分别从 `MYVOICE_HOME` 和 `MYTASTE_HOME` 加载。

## 测试

```bash
python3 -m unittest discover -s tests
```

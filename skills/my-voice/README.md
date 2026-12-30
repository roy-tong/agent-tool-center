# My Voice (`my-voice`)

独立维护的语言、语气与表达审稿 Skill（`schema: my-voice.modules/1`，`version: 3.1.0`）。

- **职责**：个人语言风格、句法语感、叙事节奏与表达审稿底线（`voice_profile`, `writing_engine`）；以「**重拳去一代/二代 AI 味、彻底清零“算账”模板词与公众号造作比喻、去硬机翻与欧化翻译腔、去跨段同构与口癖重复、自然真人沟通**」为共同底色，严格分流：
  1. **工作领域**（用户 / 客户视角与投资人视角、业务逻辑、机会与未来可能性优先，拒绝保守与 `gate`/门禁复读）；
  2. **日常领域**（以王小波为主调，按题材借鉴当年明月、史铁生、刘慈欣质地的 Blog/文章/公众号/小红书/X 表达基准；锁死单一读者视角与圈层母语真词，读者可见全文与编辑事实台账物理隔离——零 `[1]`/`¹`/`<sup>` 角标、零文末参考文献尾与裸 URL、零学术免责括号、保留 3–6 句点睛粗体金句，与 deck/汇报语域严格隔离）。
- **静态体检器**：内置零依赖检查脚本 `scripts/check_my_voice.py`（在 `manifest.json` 的 `writing_engine.executables` 中声明），自动拦截硬机翻词、欧化句法、“算账”模板词全家族（含主/备选标题）、公众号造作比喻与浮夸成语/拿腔口癖、假顿悟、跨段同构句撞车、转折词与特色词粘滞、残留角标/参考文献尾与免责括号。
- **与 `my-taste` 的分工**：`my-voice` 负责文字、语气与表达审稿，`my-taste` 负责视觉审美、色彩、版式和演示设计偏好；Folovo 与 OVO Content 按 `module_kind` 分别从 `MYVOICE_HOME` 和 `MYTASTE_HOME` 加载。

## 静态检查与测试

```bash
# 对单篇稿件做日常领域或工作领域体检
python3 scripts/check_my_voice.py <draft.md> --domain daily
python3 scripts/check_my_voice.py <proposal.md> --domain work --strict

# 运行完整契约与回归测试套件
python3 -m unittest discover -s tests -v
```

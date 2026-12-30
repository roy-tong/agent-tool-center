# Skills 索引

本目录保留第一方 skill 实体；产品仓库的 skill 不再复制或建软链，直接引用真实路径。

| skill | 真实位置 |
| --- | --- |
| `bilibili-transcript` | `../01-单环节能力/bilibili-transcript-pipeline/skills/bilibili-transcript/` |
| `iread` | `../03-场景解决方案/iRead/代码仓库/iRead/skills/iread/` |
| `folovo` | `../../01-商业项目/ovo family/Folovo/skills/folovo/` |
| `deck-humanizer` | 本目录 `deck-humanizer/`（实体） |
| `my-voice` | 本目录 `my-voice/`（实体：个人语言风格、去 AI 味、去机翻翻译腔、去重复与表达审稿系统） |
| `my-taste` | 本目录 `my-taste/`（实体：商业演示创意方向、色彩排版与视觉验收系统） |
| `product-ux-ui` | 本目录 `product-ux-ui/`（实体） |
| `shuorenhua` | 本目录 `shuorenhua/`（实体） |

## 安装到 agent

```bash
# 用户级 skill 目录（Kimi / Claude Code / 其他通用目录）
ln -s "<真实位置>" ~/.agents/skills/<name>

# Codex
ln -s "<真实位置>" ~/.codex/skills/<name>

# DSH
dsh plugin --profile desktop add "$TC/dsh-plugin"
```

产品仓库更新后，重新指向同一真实路径即可，不需要在本中心重建软链。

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
# 推荐：声明式挂载（skill-mounts.json 清单；Windows/Docker 用 --mode copy，POSIX 用 --mode auto）
python3 ../scripts/sync_skills.py --target-dir ~/.agents/skills --mode auto
python3 ../scripts/sync_skills.py --target-dir ~/.codex/skills --mode auto
# 只读自检（SHA-256 逐文件比对）：
python3 ../scripts/sync_skills.py --target-dir ~/.agents/skills --check

# 或手动挂单个链接（POSIX）：
ln -s "<真实位置>" ~/.agents/skills/<name>

# DSH
dsh plugin --profile desktop add "$TC/dsh-plugin"
```

产品仓库更新后，重新指向同一真实路径即可，不需要在本中心重建软链。

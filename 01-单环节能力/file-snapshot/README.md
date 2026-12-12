# file-snapshot

工作区文件快照与增量对比。零外部依赖，只用 macOS 自带 Ruby。

它回答两个问题：

- 与基准快照相比，哪些文件新增、修改、移动或删除了？
- 换电脑时，只需要复制哪些文件、删除哪些文件？

快照只记录文件元数据和内容哈希（**不保存文件内容**）：相对路径、类型、大小、mtime、权限位、SHA-256；符号链接记录指向目标，不跟随进入目录。

## 基准快照

- 2026-12-08 生成的基准快照在 `snapshots/` 下，用 `ls snapshots/` 查看实际文件名。
- 快照数据只保存在本机，已由本目录 `.gitignore` 排除，不会进入 `05-工具中心` 的 git 仓库。

## 一年后对比

```bash
cd "/Users/roytong/Documents/ai/05-工具中心/01-单环节能力/file-snapshot"
ruby snapshot.rb compare snapshots/2026-12-08-xxxxxx.jsonl
```

把 `2026-12-08-xxxxxx.jsonl` 换成实际文件名。命令会：

1. 重新扫描 `/Users/roytong/Documents/ai`；
2. 生成一份新快照（默认保存在 `snapshots/`，可作为下一次的基准）；
3. 与指定基准快照对比，结果写入 `diffs/diff-<时间戳>/`。

先看 `report.md` 了解总体情况，机器可读汇总在 `summary.json`。

### 结果文件

| 文件 | 含义 |
|---|---|
| `to-copy.txt` | 需要复制的相对路径（新增 + 修改 + 移动后的新路径） |
| `to-copy.tsv` | 同上，带 `status` 和字节数 |
| `to-delete.txt` | 需要删除的相对路径（删除 + 移动前的旧路径） |
| `to-delete.tsv` | 同上，带 `status` 和字节数 |
| `added.txt` / `modified.txt` / `deleted.txt` | 按类型拆分的清单 |
| `moved.tsv` | 移动配对：旧路径<TAB>新路径 |
| `touched.txt` | 内容哈希没变、只有 mtime 变化的文件（不算内容修改） |
| `report.md` | 人读汇总 |
| `summary.json` | 机器可读汇总 |

## 换电脑怎么用

前提：新电脑上已经有基准快照对应的工作区副本（或已经全量同步过一次）。快照是“差异清单”，不是文件内容备份；如果新电脑是空的，需要先全量复制一次旧工作区。

```bash
# 1) 预览要复制什么
less diffs/diff-<时间戳>/to-copy.txt

# 2) 只复制增量（保留目录结构；源目录结尾的 / 不能省）
rsync -a --files-from=diffs/diff-<时间戳>/to-copy.txt \
  "/Users/roytong/Documents/ai/" "/Volumes/新电脑/ai/"

# 3) 删除已删除/已移动的旧文件
cd "/Volumes/新电脑/ai"
while IFS= read -r p; do rm -f -- "$p"; done < \
  "/Users/roytong/Documents/ai/05-工具中心/01-单环节能力/file-snapshot/diffs/diff-<时间戳>/to-delete.txt"
```

复制完成后，把 `snapshots/` 里的基准快照和本工具一起带到新电脑（或保留在云盘/外部位置），下一次对比才有基准。

注意：

- `to-copy.txt` 里的路径相对于工作区根目录。
- 删除清单里可能留下空目录，可按需 `rmdir`。
- 如果只想“先看看”，不执行 rsync，直接读清单即可。

## 判定口径

- 修改以 SHA-256 为准，同时比较文件类型和权限位（chmod 也算修改）。
- 只有 mtime 变化、内容哈希不变：不算修改，列入 `touched.txt`，不进入复制清单。
- 移动：删除路径与新增路径的内容哈希相同，配对为移动；重命名且内容有改动时，会分别出现在删除和新增清单。
- 删除：基准快照里有、当前没有的路径。
- 空目录不记录；符号链接记录指向目标，不跟随进入。
- 不记录文件内容，快照本身约 120 MB（默认排除依赖和缓存后约 46 万条目）。

## 默认排除

为了不让依赖、缓存和 VCS 内部文件淹没结果，默认跳过：

- 目录（以及同名的符号链接）：`.git/`、`node_modules/`、`.venv/`、`venv/`、`__pycache__/`、`.pytest_cache/`、`.mypy_cache/`、`.ruff_cache/`、`.ipynb_checkpoints/`、`.tox/`、`.nox/`、`__MACOSX/`、`.next/`、`.nuxt/`、`.turbo/`、`.parcel-cache/`、`.cache/`、`DerivedData/`
- 文件：`.DS_Store`、`Thumbs.db`、`desktop.ini`、`*.pyc`、`*.pyo`、`*.swp`
- 本工具自己的 `snapshots/`、`diffs/`

需要包含这些内容时加 `--all`：

```bash
ruby snapshot.rb snapshot --all
```

只想额外排除某个目录（例如某个临时工作区）：

```bash
ruby snapshot.rb compare snapshots/xxx.jsonl \
  --exclude-prefix "01-商业项目/ovo family/Growovo/临时工作区"
```

`.git/` 被排除是有意的：git 内部文件每次提交都会大量变化，且项目仓库应整仓迁移或通过 remote 克隆，不应按文件增量搬。`node_modules/`、`.venv/` 同理，重装即可。

## 常用命令

```bash
# 生成一份新快照（不做对比）
ruby snapshot.rb snapshot

# 指定根目录和输出
ruby snapshot.rb snapshot --root "/path/to/workspace" --out "/path/to/snapshot.jsonl"

# 与基准对比，并把报告放到指定目录
ruby snapshot.rb compare snapshots/xxx.jsonl --out-dir /tmp/diff-report

# 只对比，不保留本次新快照
ruby snapshot.rb compare snapshots/xxx.jsonl --no-save
```

## 说明

- 快照是一个时间点。扫描过程中如果文件正在被修改，记录到的是扫描时的状态；建议在相对空闲时运行。
- 每次 `compare` 默认会保存新快照。以后可以拿最新的一份作为下一次基准。
- 对比时如果基准快照的根目录与当前根目录不同（例如换了电脑、路径变了），会提示，但仍按相对路径对比。
- 本工具零外部依赖，Ruby 2.6+（macOS 自带）即可。当前机器 `python3` 受 Xcode 许可限制不可用，不要依赖它。

## 自测

```bash
ruby -c snapshot.rb
```

已用临时目录验证：新增、修改、删除、移动、仅 mtime 变化、权限位变化、符号链接目标变化和排除规则。

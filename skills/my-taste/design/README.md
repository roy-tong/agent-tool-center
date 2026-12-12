# design/

Agent 可读的设计系统层。它把「审美判断」和「可执行参数」分开，避免每次生成 deck 都从提示词重新猜字体、颜色和图表语义。

## 文件

| 文件 | 作用 |
| --- | --- |
| `DESIGN.md` | 默认主题 Executive Editorial 的设计判断：色彩五层、Productive/Expressive 排版、版式、动效、语言、组件与反模式。按 Google DESIGN.md 的 YAML front matter + 固定 section 顺序组织。 |
| `tokens.json` | 六套主题的机器可读色彩 token、字体、字号、间距、圆角与动效参数；DTCG 风格 `$type` / `$value`，供脚本和 Agent 读取。 |
| `build_tokens.py` | 从 `assets/themes.css` 解析并生成 `tokens.json`。 |
| `check_tokens.py` | 校验 CSS 与 tokens 是否一致，并计算 17 组 WCAG 对比度；有失败时退出码 1。 |

## 单一事实源

- **设计判断**：`DESIGN.md`。主题选择、Productive/Expressive、图表语义、Do/Don't 以它为准。
- **主题值**：`assets/themes.css` 是运行时事实源；`tokens.json` 是它的镜像。改主题先改 CSS，再跑 `build_tokens.py`，最后 `check_tokens.py`。
- **创意 brief**：`theme` 必须是六套命名主题之一；旧的 `light` / `dark` 仍可用，分别解析为 `executive-editorial` / `brand-keynote`。单页 `light` / `dark` 只做明暗覆盖，不替换根主题的 accent 和 data 色。
- **项目选择**：某份 deck 用哪套主题、母题、密度和导出格式，写入项目自己的 `visual-lock`，不回写全局主题。

### 命名映射

`DESIGN.md` 用语义名，`tokens.json` / CSS 用实现名：

| DESIGN.md | CSS / tokens |
| --- | --- |
| `primary` | `ink` |
| `secondary` | `ink-2` |
| `text-muted` | `ink-3` |
| `tertiary` | `accent` |
| `neutral` | `bg` |
| `on-tertiary` | `accent-ink` |
| `accent-soft` | `accent-soft` |
| `cover` | `cover-bg` |
| `cover-text` | `cover-ink` |
| `data-actual` | `data-1` |
| `data-budget` | `ink-3` |
| `data-forecast` | `data-2` |
| `data-prior` | `data-5` |
| `success` / `warning` / `danger` / `info` | 同名 token |

## 用法

```bash
python3 design/build_tokens.py     # 从 themes.css 重新生成 tokens.json
python3 design/check_tokens.py     # 校验 token 一致性与 WCAG 对比度
```

`check_tokens.py` 的阈值：正文 7:1、次级文字/来源 4.5:1、强调文字 4.5:1、封面正文 7:1、封面次级 4.5:1、封面强调 3:1、状态标签 4.5:1、数据标记 3:1。它是基础门槛，不替代投影环境和真实材料的目检。

## 与 DESIGN.md 规范的关系

`DESIGN.md` 按公开规范的结构组织：YAML front matter 放默认主题 token，正文按 Overview → Colors → Typography → Layout → Elevation & Depth → Shapes → Motion → Voice & Content Strategy → Components → Do's and Don'ts 排列。

本机没有 Node，因此没有运行 `npx @google/design.md lint`；结构是手工对齐的，不声称已通过官方 CLI。后续装 Node 后，可以直接用它做结构、引用和对比度检查，再用 `export --format dtcg` 与 `tokens.json` 对照。

## 新增主题

1. 在 `assets/themes.css` 增加 `[data-theme="..."]` 块，补齐 24 个色彩 token 和 `--radius`。
2. 在 `build_tokens.py` 的 `THEMES` 列表加入主题名。
3. 跑 `build_tokens.py` 和 `check_tokens.py`；对比度不通过就改色，不降低阈值。
4. 在 `references/deck-art-direction.md` 的主题表补一行，在 `assets/preview.html` 加一个按钮。
5. 用 `assets/render.py --theme ... --audit` 跑一遍 10 个页型。

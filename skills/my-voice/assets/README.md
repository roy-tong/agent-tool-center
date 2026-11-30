# my-voice deck assets

可复制的设计资产，不是完整演示框架。用于快速起稿、设计验证和 PDF 交付；需要版本管理、组件复用或可编辑 PPTX 时，走 Slidev / Presenton。

完整 deck 先填 [`contracts/creative-direction.md`](contracts/creative-direction.md)，再做组件选择。业务页型查 [`../registry/`](../registry/)：9 个按业务语义登记的组件，带输入合同、样例、动效和导出降级；关键页允许 Custom，不强制使用组件。`assets/` 保留基础页型、图表配方和渲染/审计工具；不要从 `layouts/` 临时拼一个已经有注册组件的业务页。

## 文件

| 文件 | 用途 |
| --- | --- |
| `themes.css` | 6 套主题 token：`executive-editorial`、`venture-narrative`、`product-minimalism`、`technical-precision`、`research-intelligence`、`brand-keynote` |
| `deck.css` | 1600×900 画布、12 列网格、字号层级、L1–L5 页型组件、来源/页脚、打印规则 |
| `motion.css` / `motion.js` | 动效配方的参考实现：reveal、stagger、chart grow、flow reveal、focus、state change；默认显示最终态，加 `?motion=1` 启用参考动效；支持 reduced-motion 与打印最终态 |
| `deck.js` | `?theme=` 切换主题；`?audit=1` 检查越界、压页脚、小于 12px 的文字 |
| `layouts/` | 10 个页型：封面、场景过渡、断言、证据、对比、流程、架构、产品、表格、时间轴 |
| `charts/` | 6 个图表页型：比较、趋势、偏差、分布、关联、瀑布；配合 `references/chart-intelligence.md` 使用 |
| `preview.html` | 10 个页型的缩略预览，可切换六套主题 |
| `contracts/` | Creative Direction、Art Direction Brief、Creative Brief、Scene Plan、Asset Manifest、Motion Spec、Chart Spec、Design Recipe、Preference Record |
| `qa-scorecard.md` | 100 分评分表与硬失败检查 |
| `render.py` | 调用本机 Chrome 输出 PNG/PDF，并跑几何审计 |
| `../design/` | `DESIGN.md` 设计判断、`tokens.json` 机器可读 token、`check_tokens.py` 对比度校验 |

## 用法

1. 复制一个 `layouts/*.html` 到项目，保留对 `deck.css`、`themes.css`、`motion.css` 的引用（或把 CSS 内联）。
2. 在 `<html data-theme="...">` 选主题；需要临时换主题时加 `?theme=venture-narrative`。
3. 替换示例文案、数字和来源。所有示例数字只用于版式演示，不能直接交付。
4. 需要真实图表时，替换 SVG 数据与标签；保持同一单位、分母、来源和实际/目标区分。
5. 用 `render.py` 出图并审计：

```bash
python3 assets/render.py assets/layouts --out /tmp/deck-png --format png
python3 assets/render.py assets/layouts/evidence.html --audit
python3 assets/render.py assets/layouts --out /tmp/deck-pdf --format pdf
```

`render.py` 默认给页面加 `?static=1`，导出最终静态状态，避免截图抢在动效揭示前。`--audit` 会在页面右上角显示问题数，并输出 JSON；有问题时退出码为 1。PNG 只截取 1600×900 首屏，多页 deck 用 PDF。

## 图表页型

复制 `charts/*.html`，保留 `charts.css` 和 `deck.css`/`themes.css` 的引用；替换 SVG 数据、标签、来源。图表选型先看 `references/chart-intelligence.md`，不要先选图形再找数据。所有示例数字均为占位。

## 主题与 token

```bash
python3 design/build_tokens.py    # themes.css -> tokens.json
python3 design/check_tokens.py    # token 一致性 + 17 组 WCAG 对比度
```

改主题先改 `themes.css`，再生成 tokens，再跑对比度；不要只改一页的色号。`design/DESIGN.md` 管审美判断，`design/tokens.json` 管机器可读值。

## 边界

- 这是设计参考实现，不是动画引擎。复杂演示用 Slidev 的 `v-click`、`v-motion` 和 `transition: view-transition`。
- 主题只改 token；不要在单页里临时改字号、色号或圆角，否则跨页连续性会断。
- 示例内容中的公司、指标、客户、时间和结论均为虚构占位；交付前必须替换并核对来源。
- 不把 `preview.html` 当交付物；它只用于内部选型和视觉检查。

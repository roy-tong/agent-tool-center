# Chart recipes

6 个可直接复制的商业图表页，配合 [`../../references/chart-intelligence.md`](../../references/chart-intelligence.md) 使用。

| 文件 | 关系 | 展示什么 |
| --- | --- | --- |
| `comparison-bar.html` | 比较 / 排名 | 排序条形、目标线、单一焦点 |
| `trend-line.html` | 随时间变化 | 实际/预测分线、目标线、预测区 |
| `deviation.html` | 偏差 | 发散条形、正负偏差、零线 |
| `distribution.html` | 分布 | 直方图、主要区间、目标线 |
| `correlation.html` | 关联 | 散点、趋势线、反例标注 |
| `waterfall.html` | 构成 / 流动 | ARR 桥、增长与流失、连接线 |

## 共同规则

- 标题写结论；副标题写单位、时间窗、分母；来源行写数据源和样本限制。
- 实际值实心；预算/目标描边或虚线；预测虚线/浅色；上期弱化。
- 直接标注关键值；标注 ≤ 2 个；不靠图例让读者猜。
- 一张图只表达一个关系；辅助洞察解释 so-what，不复述数字。
- 示例数字全部是占位，交付前替换；不要保留「示例」来源。

## 用法

复制 HTML 到项目，保留 `themes.css`、`deck.css`、`charts.css` 的引用；替换 SVG 数据与标签，或在 Vega-Lite / ECharts 中重建。静态版用于 PDF/HTML；可编辑 PPTX 用 PptxGenJS / python-pptx 重建原生图表，不把截图当可编辑图表。

## 审计

```bash
python3 assets/render.py assets/charts --audit
python3 assets/render.py assets/charts --out /tmp/charts --format png
```

几何审计检查越界、压页脚、小于 12px 文字；它不检查图表口径，口径仍需人工按 `chart-intelligence.md` 核对。

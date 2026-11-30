"""Render the my-voice presentation components to static HTML.

The component contracts live in ``registry/index.json``; this module is the
reference implementation. Everything is standard-library Python and plain
HTML/CSS/SVG so a deck can be rendered offline and inspected without a build
step. SaaS component libraries (Magic UI, Aceternity, Inspira) are research
references, not runtime dependencies.
"""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional

DEFAULT_BRAND = "MY VOICE / COMPONENT LAB"


def esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def as_list(value: Any) -> List[Any]:
    return value if isinstance(value, list) else []


def as_dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _header(brand: str, eyebrow: str) -> str:
    return (
        '<header class="slide-head">'
        f'<div class="brand">{esc(brand)}</div>'
        f'<div class="eyebrow">{esc(eyebrow)}</div>'
        "</header>"
    )


def _source(source: str, note: str = "示例内容 · 交付前替换") -> str:
    if not source:
        return ""
    return (
        '<div class="source">'
        f"<span>{esc(source)}</span><span>{esc(note)}</span>"
        "</div>"
    )


def _note(data: Dict[str, Any], deck: Dict[str, Any]) -> str:
    return str(data.get("source_note") or deck.get("source_note") or "示例内容 · 交付前替换")


def _footer(brand: str, page: int, total: int) -> str:
    return (
        '<div class="footer">'
        f"<span>{esc(brand)}</span><span>{page:02d} / {total:02d}</span>"
        "</div>"
    )


def shell(
    inner: str,
    *,
    brand: str,
    page: int,
    total: int,
    source: str = "",
    classes: str = "",
    density: str = "L2",
    note: str = "示例内容 · 交付前替换",
) -> str:
    return (
        f'<section class="slide {esc(classes)}" data-density="{esc(density)}">'
        f"{inner}"
        f"{_source(source, note)}"
        f"{_footer(brand, page, total)}"
        "</section>"
    )


# ---------------------------------------------------------------------------
# 01 brand.hero-statement
# ---------------------------------------------------------------------------


def _motif(kind: str) -> str:
    if kind == "grid":
        return """
<svg viewBox="0 0 360 360" aria-hidden="true">
  <g class="m-line" fill="none" stroke-width="1">
    <path d="M40 60H320M40 120H320M40 180H320M40 240H320M40 300H320"/>
    <path d="M60 40V320M120 40V320M180 40V320M240 40V320M300 40V320"/>
  </g>
  <circle class="m-fill" cx="180" cy="180" r="84"/>
</svg>"""
    if kind == "line":
        return """
<svg viewBox="0 0 360 360" aria-hidden="true">
  <path class="m-fill" d="M20 290 L110 220 L190 250 L270 120 L340 150 L340 340 L20 340 Z"/>
  <path class="m-line" fill="none" stroke-width="2" d="M20 290 L110 220 L190 250 L270 120 L340 150"/>
  <circle class="m-fill" cx="270" cy="120" r="8"/>
</svg>"""
    return """
<svg viewBox="0 0 360 360" aria-hidden="true">
  <g class="m-line" fill="none" stroke-width="1">
    <circle cx="180" cy="180" r="150"/>
    <circle cx="180" cy="180" r="112"/>
    <circle cx="180" cy="180" r="74"/>
    <path d="M180 30V330M30 180H330"/>
  </g>
  <circle class="m-fill" cx="180" cy="180" r="34"/>
</svg>"""


def render_hero_statement(data: Dict[str, Any], page: int, total: int, deck: Dict[str, Any]) -> str:
    brand = data.get("brand") or deck.get("brand") or DEFAULT_BRAND
    proof = as_list(data.get("proof_points"))[:3]
    proof_html = "".join(
        '<div class="c-proof-item">'
        f'<div class="c-proof-value">{esc(item.get("value"))}</div>'
        f'<div class="c-proof-label">{esc(item.get("label"))}</div>'
        "</div>"
        for item in proof
        if isinstance(item, dict)
    )
    meta = "".join(f"<span>{esc(item)}</span>" for item in as_list(data.get("meta"))[:4])
    source = data.get("source") or ""
    source_html = (
        f'<div class="c-cover-source">{esc(source)}</div>' if source else ""
    )
    statement = str(data.get("statement") or "")
    statement_html = "<br>".join(esc(line) for line in statement.split("\n"))
    return f"""
<section class="slide slide--cover c-hero" data-density="L1">
  <div class="cover-top">
    <div class="brand">{esc(brand)}</div>
    <div class="eyebrow">{esc(data.get("eyebrow") or "核心命题")}</div>
  </div>
  <div class="cover-main">
    <h1 class="cover-title">{statement_html}</h1>
    <p class="cover-lede">{esc(data.get("lede"))}</p>
    <div class="c-proof">{proof_html}</div>
  </div>
  <div class="cover-foot">
    <div class="meta">{meta}</div>
    <div>{source_html}</div>
  </div>
  <div class="motif c-motif">{_motif(str(data.get("motif") or "rings"))}</div>
</section>"""


# ---------------------------------------------------------------------------
# 02 evidence.fact-grid
# ---------------------------------------------------------------------------

STATUS_LABEL = {
    "supported": "已支持",
    "partial": "部分支持",
    "unverified": "未证实",
}


def render_fact_grid(data: Dict[str, Any], page: int, total: int, deck: Dict[str, Any]) -> str:
    brand = data.get("brand") or deck.get("brand") or DEFAULT_BRAND
    variant = str(data.get("variant") or "")
    facts = [item for item in as_list(data.get("facts")) if isinstance(item, dict)]
    if variant == "lead":
        facts = facts[:4]
    cards = []
    for item in facts[:6]:
        status = str(item.get("status") or "unverified")
        label = STATUS_LABEL.get(status, status)
        cards.append(
            '<article class="c-fact" data-motion="stagger">'
            '<div class="c-fact-top">'
            f'<span class="c-eid">{esc(item.get("id") or "E?")}</span>'
            f'<span class="c-status is-{esc(status)}">{esc(label)}</span>'
            "</div>"
            f'<p class="c-claim">{esc(item.get("claim"))}</p>'
            '<div class="c-fact-meta">'
            f'<span>{esc(item.get("source"))}</span>'
            f'<span>{esc(item.get("date"))}</span>'
            "</div>"
            "</article>"
        )
    gap = data.get("gap") or ""
    gap_html = (
        '<div class="c-gap"><span>未覆盖</span>'
        f"<p>{esc(gap)}</p></div>"
        if gap
        else ""
    )
    inner = (
        _header(brand, str(data.get("eyebrow") or "证据 / EVIDENCE"))
        + '<div class="slide-body">'
        f'<h1 class="title">{esc(data.get("title"))}</h1>'
        f'<p class="lede">{esc(data.get("lede"))}</p>'
        f'<div class="c-facts{" is-lead" if variant == "lead" else (" is-dense" if len(cards) > 4 else "")}" data-motion="stagger">{ "".join(cards) }</div>'
        f"{gap_html}"
        "</div>"
    )
    return shell(
        inner,
        brand=brand,
        page=page,
        total=total,
        source=str(data.get("source") or ""),
        note=_note(data, deck),
        classes="c-facts-slide",
        density="L4",
    )


# ---------------------------------------------------------------------------
# 03 finance.metric-trend
# ---------------------------------------------------------------------------


def _direction(value: str) -> str:
    return "up" if value == "up" else ("down" if value == "down" else "flat")


def _line_chart(series: Dict[str, Any]) -> str:
    values = [float(v) for v in as_list(series.get("values")) if isinstance(v, (int, float))]
    labels = [str(v) for v in as_list(series.get("labels"))]
    if len(values) < 2:
        return '<div class="c-chart-empty">趋势数据不足，至少需要两个同口径数据点。</div>'
    integer_ticks = all(float(value).is_integer() for value in values)
    def tick(value: float) -> str:
        return f"{value:.0f}" if integer_ticks else f"{value:.1f}"
    width, height = 760, 320
    left, right, top, bottom = 56, 24, 28, 44
    plot_w = width - left - right
    plot_h = height - top - bottom
    low, high = min(values), max(values)
    if high == low:
        high = low + 1
    step = plot_w / (len(values) - 1)
    points = []
    for index, value in enumerate(values):
        x = left + step * index
        y = top + plot_h - ((value - low) / (high - low)) * plot_h
        points.append((x, y, value))
    polyline = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in points)
    area = (
        f"{left:.1f},{top + plot_h:.1f} "
        + polyline
        + f" {points[-1][0]:.1f},{top + plot_h:.1f}"
    )
    grid = []
    for index in range(5):
        y = top + (plot_h / 4) * index
        value = high - ((high - low) / 4) * index
        grid.append(f'<line class="c-grid" x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}"/>')
        grid.append(
            f'<text class="c-axis-label" x="{left - 12}" y="{y + 4:.1f}" text-anchor="end">{tick(value)}</text>'
        )
    dots = "".join(
        f'<circle class="c-dot" cx="{x:.1f}" cy="{y:.1f}" r="4"/>' for x, y, _ in points
    )
    value_labels = "".join(
        f'<text class="c-value-label" x="{x:.1f}" y="{y - 14:.1f}" text-anchor="middle">{tick(value)}</text>'
        for x, y, value in points
    )
    x_labels = "".join(
        f'<text class="c-axis-label" x="{left + step * index:.1f}" y="{height - 12}" text-anchor="middle">{esc(label)}</text>'
        for index, label in enumerate(labels[: len(values)])
    )
    return f"""
<figure class="c-chart">
  <svg viewBox="0 0 {width} {height}" role="img" aria-label="{esc(series.get("label") or "趋势")}">
    {''.join(grid)}
    <line class="c-axis" x1="{left}" y1="{top + plot_h}" x2="{width - right}" y2="{top + plot_h}"/>
    <polygon class="c-area" points="{area}"/>
    <polyline class="c-line" points="{polyline}"/>
    {dots}
    {value_labels}
    {x_labels}
  </svg>
  <figcaption class="c-chart-caption">
    <span>{esc(series.get("label") or "趋势")}</span>
    <span>{esc(series.get("unit") or "")} · 同口径</span>
  </figcaption>
</figure>"""


def render_metric_trend(data: Dict[str, Any], page: int, total: int, deck: Dict[str, Any]) -> str:
    brand = data.get("brand") or deck.get("brand") or DEFAULT_BRAND
    metrics = [item for item in as_list(data.get("metrics")) if isinstance(item, dict)][:3]
    metric_html = []
    for item in metrics:
        direction = _direction(str(item.get("direction") or "flat"))
        metric_html.append(
            '<div class="c-metric">'
            f'<div class="c-metric-top"><span class="c-metric-value">{esc(item.get("value"))}'
            f'<small>{esc(item.get("unit"))}</small></span>'
            f'<span class="c-trend is-{direction}">{esc(item.get("note"))}</span></div>'
            f'<div class="c-metric-label">{esc(item.get("label"))}</div>'
            "</div>"
        )
    insight = data.get("insight") or ""
    insight_html = (
        f'<div class="takeaway"><strong>判断</strong><span>{esc(insight)}</span></div>'
        if insight
        else ""
    )
    inner = (
        _header(brand, str(data.get("eyebrow") or "经营 / METRICS"))
        + '<div class="slide-body">'
        f'<h1 class="title">{esc(data.get("title"))}</h1>'
        f'<p class="lede">{esc(data.get("lede"))}</p>'
        '<div class="c-metric-layout">'
        f'<div class="c-metrics">{"".join(metric_html)}</div>'
        f'{_line_chart(as_dict(data.get("series")))}'
        "</div>"
        f"{insight_html}"
        "</div>"
    )
    return shell(
        inner,
        brand=brand,
        page=page,
        total=total,
        source=str(data.get("source") or ""),
        note=_note(data, deck),
        classes="c-metric-slide",
        density="L4",
    )


# ---------------------------------------------------------------------------
# 04 product.business-bento
# ---------------------------------------------------------------------------


def render_business_bento(data: Dict[str, Any], page: int, total: int, deck: Dict[str, Any]) -> str:
    brand = data.get("brand") or deck.get("brand") or DEFAULT_BRAND
    items = [item for item in as_list(data.get("items")) if isinstance(item, dict)][:6]
    variant = str(data.get("variant") or "")
    cards = []
    for index, item in enumerate(items, start=1):
        span = "" if variant == "hero" else f" span-{esc(item.get('span') or 'normal')}"
        accent = " is-accent" if item.get("accent") else ""
        cards.append(
            f'<article class="c-bento-card{span}{accent}" data-motion="stagger">'
            f'<div class="c-bento-no">{index:02d}</div>'
            f'<div class="c-bento-label">{esc(item.get("label"))}</div>'
            f'<div class="c-bento-value">{esc(item.get("value"))}</div>'
            f'<p class="c-bento-desc">{esc(item.get("desc"))}</p>'
            "</article>"
        )
    inner = (
        _header(brand, str(data.get("eyebrow") or "产品矩阵 / PORTFOLIO"))
        + '<div class="slide-body">'
        f'<h1 class="title">{esc(data.get("title"))}</h1>'
        f'<p class="lede">{esc(data.get("lede"))}</p>'
        f'<div class="c-bento{" is-hero" if variant == "hero" else ""}" data-motion="stagger">{"".join(cards)}</div>'
        "</div>"
    )
    return shell(
        inner,
        brand=brand,
        page=page,
        total=total,
        source=str(data.get("source") or ""),
        note=_note(data, deck),
        classes="c-bento-slide",
        density="L3",
    )


# ---------------------------------------------------------------------------
# 05 workflow.animated-flow
# ---------------------------------------------------------------------------


def render_workflow(data: Dict[str, Any], page: int, total: int, deck: Dict[str, Any]) -> str:
    brand = data.get("brand") or deck.get("brand") or DEFAULT_BRAND
    steps = [item for item in as_list(data.get("steps")) if isinstance(item, dict)][:5]
    active = str(data.get("active_step") or "")
    variant = str(data.get("variant") or "")
    focus_index = active or (str(steps[0].get("no")) if steps else "")
    columns = " ".join(
        "1.8fr" if str(item.get("no")) == focus_index else "1fr" for item in steps
    )
    step_html = []
    for item in steps:
        is_active = " is-active" if active and str(item.get("no")) == active else ""
        step_html.append(
            f'<div class="flow-step{is_active}" data-motion="flow_reveal">'
            f'<span class="step-no">{esc(item.get("no"))}</span>'
            f'<h3>{esc(item.get("title"))}</h3>'
            f'<p>{esc(item.get("desc"))}</p>'
            + (f'<p class="step-detail">{esc(item.get("detail"))}</p>' if item.get("detail") else "")
            + f'<div class="step-out"><span>{esc(data.get("output_label") or "产出")}</span>{esc(item.get("output"))}</div>'
            "</div>"
        )
    notes = (
        '<div class="flow-note">'
        f'<span>{esc(data.get("note_left"))}</span>'
        f'<span>{esc(data.get("note_right"))}</span>'
        "</div>"
    )
    inner = (
        _header(brand, str(data.get("eyebrow") or "工作流 / WORKFLOW"))
        + '<div class="slide-body">'
        f'<h1 class="title">{esc(data.get("title"))}</h1>'
        f'<p class="lede">{esc(data.get("lede"))}</p>'
        f'<div class="flow{" is-focus" if variant == "focus" else ""}" style="grid-template-columns: {columns}" data-motion="flow_reveal">{"".join(step_html)}</div>'
        f"{notes}"
        "</div>"
    )
    return shell(
        inner,
        brand=brand,
        page=page,
        total=total,
        source=str(data.get("source") or ""),
        note=_note(data, deck),
        classes="c-flow-slide",
        density="L3",
    )


# ---------------------------------------------------------------------------
# 06 product.walkthrough
# ---------------------------------------------------------------------------


def render_walkthrough(data: Dict[str, Any], page: int, total: int, deck: Dict[str, Any]) -> str:
    brand = data.get("brand") or deck.get("brand") or DEFAULT_BRAND
    ui = as_dict(data.get("ui"))
    tabs = "".join(
        f'<span class="c-tab{" is-active" if index == 0 else ""}">{esc(tab)}</span>'
        for index, tab in enumerate(as_list(ui.get("tabs"))[:4])
    )
    rows = "".join(
        '<div class="c-ui-row">'
        f'<span>{esc(row.get("label"))}</span>'
        f'<strong>{esc(row.get("value"))}</strong>'
        "</div>"
        for row in as_list(ui.get("rows"))[:5]
        if isinstance(row, dict)
    )
    callouts = []
    for index, item in enumerate(as_list(data.get("callouts"))[:3], start=1):
        callouts.append(
            '<div class="callout">'
            f'<div class="callout-no">0{index}</div>'
            f'<h3>{esc(item.get("title"))}</h3>'
            f'<p>{esc(item.get("desc"))}</p>'
            "</div>"
        )
    metrics = "".join(
        f'<div><span>{esc(item.get("label"))}</span><strong>{esc(item.get("value"))}</strong></div>'
        for item in as_list(data.get("metrics"))[:3]
        if isinstance(item, dict)
    )
    metrics_html = f'<div class="product-metrics">{metrics}</div>' if metrics else ""
    inner = (
        _header(brand, str(data.get("eyebrow") or "产品 / WALKTHROUGH"))
        + '<div class="slide-body">'
        f'<h1 class="title">{esc(data.get("title"))}</h1>'
        f'<p class="lede">{esc(data.get("lede"))}</p>'
        '<div class="product c-product">'
        '<div class="product-media">'
        '<div class="c-browser" role="img" aria-label="示例产品界面">'
        '<div class="c-browser-bar"><span></span><span></span><span></span>'
        f'<em>{esc(ui.get("title"))}</em></div>'
        f'<div class="c-browser-tabs">{tabs}</div>'
        f'<div class="c-browser-body">{rows}'
        f'<div class="c-browser-note">{esc(ui.get("note") or "示例界面，非真实截图")}</div>'
        "</div></div>"
        '<div class="media-label">示例界面 · 非真实截图</div>'
        "</div>"
        '<div class="product-copy">'
        f'{"".join(callouts)}{metrics_html}'
        "</div>"
        "</div>"
        "</div>"
    )
    return shell(
        inner,
        brand=brand,
        page=page,
        total=total,
        source=str(data.get("source") or ""),
        note=_note(data, deck),
        classes="c-walkthrough-slide",
        density="L3",
    )


# ---------------------------------------------------------------------------
# 07 roadmap.milestone-story
# ---------------------------------------------------------------------------


def render_milestone_story(data: Dict[str, Any], page: int, total: int, deck: Dict[str, Any]) -> str:
    brand = data.get("brand") or deck.get("brand") or DEFAULT_BRAND
    milestones = [item for item in as_list(data.get("milestones")) if isinstance(item, dict)][:4]
    items = []
    for item in milestones:
        now = bool(item.get("now"))
        items.append(
            f'<div class="tl-item{" is-now" if now else ""}" data-motion="stagger">'
            + ('<span class="tl-now">当前</span>' if now else "")
            + '<span class="tl-dot"></span>'
            f'<div class="tl-phase">{esc(item.get("phase"))}</div>'
            f'<div class="tl-name">{esc(item.get("name"))}</div>'
            f'<p class="tl-desc">{esc(item.get("desc"))}</p>'
            '<div class="tl-evidence"><span>退出标准</span>'
            f'<p>{esc(item.get("evidence"))}</p></div>'
            "</div>"
        )
    inner = (
        _header(brand, str(data.get("eyebrow") or "路线图 / ROADMAP"))
        + '<div class="slide-body">'
        f'<h1 class="title">{esc(data.get("title"))}</h1>'
        f'<p class="lede">{esc(data.get("lede"))}</p>'
        f'<div class="timeline c-timeline" data-motion="stagger">{"".join(items)}</div>'
        + (f'<div class="c-focus-band"><span>当前焦点</span><p>{esc(data.get("focus"))}</p></div>' if data.get("focus") else "")
        + "</div>"
    )
    return shell(
        inner,
        brand=brand,
        page=page,
        total=total,
        source=str(data.get("source") or ""),
        note=_note(data, deck),
        classes="c-milestone-slide",
        density="L3",
    )


# ---------------------------------------------------------------------------
# 08 strategy.decision-matrix
# ---------------------------------------------------------------------------


def _rating(value: str) -> str:
    text = str(value or "").strip()
    level = {"高": 3, "强": 3, "中": 2, "低": 1, "弱": 1}.get(text, 2)
    dots = "".join(
        f'<i class="{"is-on" if index < level else ""}"></i>' for index in range(3)
    )
    return f'<span class="c-rating" title="{esc(text)}"><span>{dots}</span>{esc(text)}</span>'


def render_decision_matrix(data: Dict[str, Any], page: int, total: int, deck: Dict[str, Any]) -> str:
    brand = data.get("brand") or deck.get("brand") or DEFAULT_BRAND
    options = [str(item) for item in as_list(data.get("options"))[:3]]
    criteria = [str(item) for item in as_list(data.get("criteria"))[:6]]
    matrix = [item for item in as_list(data.get("matrix")) if isinstance(item, dict)]
    if not matrix:
        raw_cells = as_list(data.get("cells"))
        matrix = [
            {"criterion": criteria[index] if index < len(criteria) else "", "values": row}
            for index, row in enumerate(raw_cells[: len(criteria)])
            if isinstance(row, list)
        ]
    head = "".join(
        f'<div class="matrix-head{" is-accent" if index == 0 else ""}">{esc(option)}</div>'
        for index, option in enumerate(options)
    )
    rows = []
    for item in matrix[: len(criteria) or 6]:
        values = as_list(item.get("values"))[: len(options)]
        cells = "".join(
            f'<div class="matrix-cell{" is-accent" if index == 0 else ""}">{_rating(value)}</div>'
            for index, value in enumerate(values)
        )
        rows.append(
            f'<div class="matrix-label">{esc(item.get("criterion"))}</div>{cells}'
        )
    recommendation = data.get("recommendation") or ""
    inner = (
        _header(brand, str(data.get("eyebrow") or "决策 / DECISION"))
        + '<div class="slide-body">'
        f'<h1 class="title">{esc(data.get("title"))}</h1>'
        f'<p class="lede">{esc(data.get("lede"))}</p>'
        '<div class="matrix c-matrix" style="grid-template-columns:1.1fr repeat('
        f'{max(len(options), 1)}, 1fr)">'
        '<div class="matrix-head">评价标准</div>'
        f"{head}{''.join(rows)}"
        "</div>"
        '<div class="takeaway c-decision"><strong>建议</strong>'
        f"<span>{esc(recommendation)}</span></div>"
        "</div>"
    )
    return shell(
        inner,
        brand=brand,
        page=page,
        total=total,
        source=str(data.get("source") or ""),
        note=_note(data, deck),
        classes="c-decision-slide",
        density="L4",
    )


# ---------------------------------------------------------------------------
# 09 product.exploded-view
# ---------------------------------------------------------------------------


def render_exploded_view(data: Dict[str, Any], page: int, total: int, deck: Dict[str, Any]) -> str:
    brand = data.get("brand") or deck.get("brand") or DEFAULT_BRAND
    parts = [item for item in as_list(data.get("parts")) if isinstance(item, dict)][:5]
    slabs = []
    colors = ["var(--data-1)", "var(--data-2)", "var(--data-3)", "var(--data-4)", "var(--data-5)"]
    for index, item in enumerate(parts):
        y = 70 + index * 82
        color = colors[index % len(colors)]
        slabs.append(
            f'<g class="c-slab">'
            f'<polygon points="150,{y} 390,{y - 44} 650,{y} 410,{y + 44}" fill="var(--surface)" stroke="{color}" stroke-width="2"/>'
            f'<polygon points="150,{y} 410,{y + 44} 410,{y + 62} 150,{y + 18}" fill="{color}" opacity="0.18"/>'
            f'<polygon points="410,{y + 44} 650,{y} 650,{y + 18} 410,{y + 62}" fill="{color}" opacity="0.08"/>'
            f'<text class="c-slab-no" x="128" y="{y + 8}" text-anchor="end">{esc(item.get("no"))}</text>'
            f'<text class="c-slab-name" x="670" y="{y + 4}">{esc(item.get("name"))}</text>'
            "</g>"
        )
    if parts:
        top = 70
        bottom = 70 + (len(parts) - 1) * 82 + 62
        guide = (
            f'<line class="c-guide" x1="410" y1="{top - 52}" x2="410" y2="{bottom + 16}"/>'
            f'<line class="c-guide" x1="410" y1="{top - 52}" x2="398" y2="{top - 44}"/>'
            f'<line class="c-guide" x1="410" y1="{top - 52}" x2="422" y2="{top - 44}"/>'
            f'<line class="c-guide" x1="410" y1="{bottom + 16}" x2="398" y2="{bottom + 8}"/>'
            f'<line class="c-guide" x1="410" y1="{bottom + 16}" x2="422" y2="{bottom + 8}"/>'
        )
    else:
        guide = ""
    part_list = "".join(
        '<div class="c-part">'
        f'<span>{esc(item.get("no"))}</span>'
        f'<div><strong>{esc(item.get("name"))}</strong><p>{esc(item.get("desc"))}</p></div>'
        "</div>"
        for item in parts
    )
    inner = (
        _header(brand, str(data.get("eyebrow") or "结构 / EXPLODED VIEW"))
        + '<div class="slide-body">'
        f'<h1 class="title">{esc(data.get("title"))}</h1>'
        f'<p class="lede">{esc(data.get("lede"))}</p>'
        '<div class="c-exploded">'
        '<figure class="c-exploded-figure">'
        '<svg viewBox="0 0 760 520" role="img" aria-label="概念分解图">'
        f"{guide}{''.join(slabs)}"
        "</svg>"
        f'<figcaption class="c-figure-note">{esc(data.get("view_label") or "概念分解图 · 非实拍 · 非工程图")}</figcaption>'
        "</figure>"
        f'<aside class="c-parts">{part_list}</aside>'
        "</div>"
        "</div>"
    )
    return shell(
        inner,
        brand=brand,
        page=page,
        total=total,
        source=str(data.get("source") or ""),
        note=_note(data, deck),
        classes="c-exploded-slide",
        density="L3",
    )


RENDERERS = {
    "brand.hero-statement": render_hero_statement,
    "evidence.fact-grid": render_fact_grid,
    "finance.metric-trend": render_metric_trend,
    "product.business-bento": render_business_bento,
    "workflow.animated-flow": render_workflow,
    "product.walkthrough": render_walkthrough,
    "roadmap.milestone-story": render_milestone_story,
    "strategy.decision-matrix": render_decision_matrix,
    "product.exploded-view": render_exploded_view,
}


def render(component_id: str, data: Dict[str, Any], *, page: int = 1, total: int = 1, deck: Optional[Dict[str, Any]] = None) -> str:
    if component_id not in RENDERERS:
        raise KeyError(f"unknown component: {component_id}")
    return RENDERERS[component_id](data, page, total, deck or {})

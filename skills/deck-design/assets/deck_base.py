"""Reusable python-pptx helpers for the deck-design skill (16:9, 13.333x7.5in)."""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree


def rgb(h):
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


BG = "F7F4EA"
DARK = "0F241B"
GREEN = "1F4D35"
MID = "4F7A5E"
GOLD = "C9A227"
RED = "A33B2E"
TEXT = "1B241E"
MUTED = "5F6B60"
LINE = "D8DECF"
CARD = "EFEBDD"
WHITE = "FFFFFF"
LIGHT = "E7EDE3"
FONT = "PingFang SC"
W, H = 13.333, 7.5
M = 0.62
TOTAL_PAGES = 24


def new_deck():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    return prs


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def tx(slide, text, x, y, w, h, size=12, color=TEXT, bold=False,
       align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0, font=FONT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = line
        f = r.font
        f.name = font
        f.size = Pt(size)
        f.bold = bold
        f.color.rgb = rgb(color)
    return tb


def rect(slide, x, y, w, h, fill=CARD, line=None, radius=None, line_w=0.75, dash=None):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius:
        try:
            sh.adjustments[0] = radius
        except Exception:
            pass
    if fill:
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(fill)
    else:
        sh.fill.background()
    if line:
        sh.line.color.rgb = rgb(line)
        sh.line.width = Pt(line_w)
        if dash:
            sh.line.dash_style = dash
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    sp = sh._element
    style = sp.find(qn("p:style"))
    if style is not None:
        sp.remove(style)
    if sh.has_text_frame:
        sh.text_frame.text = ""
    return sh


def line(slide, x1, y1, x2, y2, color=LINE, width=1.0, arrow=False):
    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    conn.line.color.rgb = rgb(color)
    conn.line.width = Pt(width)
    if arrow:
        ln = conn.line._get_or_add_ln()
        tail = etree.SubElement(ln, qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
    return conn


def furniture(slide, kicker, title, lede=None, page=None, source=None, dark=False):
    fg = WHITE if dark else TEXT
    muted = "A9B9A8" if dark else MUTED
    tx(slide, kicker, M, 0.30, 9.0, 0.24, 10.5, GOLD if not dark else GOLD, True)
    tx(slide, title, M, 0.54, 12.1, 0.82, 27, fg, True, spacing=1.05)
    if lede:
        tx(slide, lede, M, 1.36, 12.1, 0.42, 12.5, muted, False, spacing=1.1)
    if source:
        tx(slide, source, M, 6.58, 12.1, 0.18, 8, muted)
    line(slide, M, 6.82, W - M, 6.82, LINE if not dark else "355043", 0.75)
    tx(slide, "OVO · 产品判断 / 增长执行 / 费用与交付核验", M, 6.87, 8.5, 0.12, 7.5, muted)
    if page is not None:
        tx(slide, f"{page:02d} / {TOTAL_PAGES:02d}", W - M - 0.9, 6.87, 0.9, 0.12, 7.5, muted, align=PP_ALIGN.RIGHT)


def band(slide, text, x=M, y=6.10, w=None, h=0.38, fill=DARK, color=BG, size=11.5, label=None):
    w = w or (W - 2 * M)
    rect(slide, x, y, w, h, fill)
    if label:
        tx(slide, label, x + 0.16, y + 0.09, 1.5, 0.22, 8.5, GOLD)
        tx(slide, text, x + 1.55, y + 0.07, w - 1.7, h - 0.12, size, color, False, spacing=1.05)
    else:
        tx(slide, text, x + 0.16, y + 0.07, w - 0.32, h - 0.12, size, color, False, spacing=1.05)


def card(slide, x, y, w, h, label, title, body, fill=CARD, accent=GOLD, title_size=15, body_size=10.5):
    rect(slide, x, y, w, h, fill, line=LINE, line_w=0.5)
    tx(slide, label, x + 0.18, y + 0.16, w - 0.36, 0.2, 8.5, accent, True)
    tx(slide, title, x + 0.18, y + 0.42, w - 0.36, 0.34, title_size, TEXT, True)
    tx(slide, body, x + 0.18, y + 0.82, w - 0.36, h - 0.95, body_size, MUTED, False, spacing=1.12)


def kpi(slide, x, y, w, number, unit, label, sub="", color=TEXT, num_size=34, label_size=10.5):
    tx(slide, number, x, y, w, 0.62, num_size, color, True)
    if unit:
        tx(slide, unit, x + 0.02 + len(number) * num_size * 0.0075, y + 0.30, 0.6, 0.22, 11, GOLD, True)
    tx(slide, label, x, y + 0.66, w, 0.24, label_size, TEXT, True)
    if sub:
        tx(slide, sub, x, y + 0.92, w, 0.22, 8.5, MUTED)


def _no_borders(cell):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        ln = tcPr.find(qn(tag))
        if ln is None:
            ln = etree.SubElement(tcPr, qn(tag))
        ln.set("w", "0")
        for child in list(ln):
            ln.remove(child)
        etree.SubElement(ln, qn("a:noFill"))


def table(slide, headers, rows, x, y, w, col_widths, row_h=0.30, header_h=0.32,
          font=9.5, header_font=9, header_fill=DARK, body_fill=BG, alt_fill=WHITE,
          text_color=TEXT, header_color=BG, bold_first=True):
    nrows = len(rows) + 1
    ncols = len(headers)
    gt = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(w), Inches(header_h + row_h * len(rows)))
    tbl = gt.table
    tbl.first_row = False
    tbl.horz_banding = False
    for i, cw in enumerate(col_widths):
        tbl.columns[i].width = Inches(cw)
    tbl.rows[0].height = Inches(header_h)
    for r in range(1, nrows):
        tbl.rows[r].height = Inches(row_h)
    for c in range(ncols):
        cell = tbl.cell(0, c)
        cell.fill.solid(); cell.fill.fore_color.rgb = rgb(header_fill)
        cell.margin_left = cell.margin_right = Inches(0.06)
        cell.margin_top = cell.margin_bottom = Inches(0.03)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run(); r.text = headers[c]
        r.font.name = FONT; r.font.size = Pt(header_font); r.font.bold = True; r.font.color.rgb = rgb(header_color)
        _no_borders(cell)
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.fill.solid(); cell.fill.fore_color.rgb = rgb(alt_fill if ri % 2 == 0 else body_fill)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run(); r.text = str(val)
            r.font.name = FONT; r.font.size = Pt(font)
            r.font.bold = bool(bold_first and ci == 0)
            r.font.color.rgb = rgb(text_color)
            _no_borders(cell)
    return gt


def chart_bar(slide, cats, vals, x, y, w, h, color=GREEN, horizontal=False,
              number_format='#,##0', max_val=None, label_size=9, cat_size=9):
    if horizontal:
        cats = list(reversed(cats))
        vals = list(reversed(vals))
    data = CategoryChartData()
    data.categories = cats
    data.add_series("v", vals)
    ct = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    gf = slide.shapes.add_chart(ct, Inches(x), Inches(y), Inches(w), Inches(h), data)
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = False
    ch.font.name = FONT
    ch.font.size = Pt(cat_size)
    ch.font.color.rgb = rgb(TEXT)
    plot = ch.plots[0]
    plot.gap_width = 55
    plot.vary_by_categories = False
    ser = plot.series[0]
    ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(color)
    ser.format.line.fill.background()
    plot.has_data_labels = True
    ser.has_data_labels = True
    dl = ser.data_labels
    dl.show_value = True
    dl.font.size = Pt(label_size)
    dl.font.name = FONT
    dl.font.color.rgb = rgb(TEXT)
    dl.number_format = number_format
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    va = ch.value_axis
    va.visible = False
    va.has_major_gridlines = False
    if max_val:
        va.maximum_scale = max_val
        va.minimum_scale = 0
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(cat_size)
    ca.tick_labels.font.name = FONT
    ca.format.line.color.rgb = rgb(LINE)
    try:
        ch.chart_area.format.line.fill.background()
        ch.chart_area.format.fill.background()
    except Exception:
        pass
    return gf


def kpi_row(slide, items, x=M, y=1.95, w=None, gap=0.25, num_size=34):
    w = w or (W - 2 * M)
    n = len(items)
    cw = (w - gap * (n - 1)) / n
    for i, (num, unit, label, sub) in enumerate(items):
        kpi(slide, x + i * (cw + gap), y, cw, num, unit, label, sub, num_size=num_size)


def matrix(slide, x, y, w, h, xlab, ylab, points, xlow, xhigh, ylow, yhigh):
    rect(slide, x, y, w, h, LIGHT)
    line(slide, x + w / 2, y, x + w / 2, y + h, "B9C7B4", 1)
    line(slide, x, y + h / 2, x + w, y + h / 2, "B9C7B4", 1)
    tx(slide, xlab, x, y + h + 0.06, w, 0.2, 9, MUTED, align=PP_ALIGN.CENTER)
    tx(slide, ylab, x - 0.05, y - 0.28, w, 0.2, 9, MUTED)
    tx(slide, xlow, x + 0.05, y + h - 0.24, w / 2 - 0.1, 0.2, 8, MUTED)
    tx(slide, xhigh, x + w / 2 + 0.05, y + h - 0.24, w / 2 - 0.1, 0.2, 8, MUTED, align=PP_ALIGN.RIGHT)
    tx(slide, ylow, x + 0.05, y + h - 0.24, 1.2, 0.2, 8, MUTED)
    for name, px, py, col in points:
        cx = x + px * w
        cy = y + (1 - py) * h
        rect(slide, cx - 0.06, cy - 0.06, 0.12, 0.12, col, None, radius=0.5)
        tx(slide, name, cx + 0.10, cy - 0.12, 1.9, 0.24, 8.5, TEXT)


def chevron(slide, steps, x=M, y=2.05, w=None, h=1.55, gap=0.08):
    w = w or (W - 2 * M)
    n = len(steps)
    cw = (w - gap * (n - 1)) / n
    for i, (no, title, body) in enumerate(steps):
        cx = x + i * (cw + gap)
        rect(slide, cx, y, cw, h, CARD if i % 2 == 0 else LIGHT)
        tx(slide, no, cx + 0.14, y + 0.12, 1.0, 0.18, 8, GOLD, True)
        tx(slide, title, cx + 0.14, y + 0.36, cw - 0.28, 0.28, 14, TEXT, True)
        tx(slide, body, cx + 0.14, y + 0.70, cw - 0.28, h - 0.80, 9.5, MUTED, False, spacing=1.1)


def timeline_v(slide, items, x, y, w, h, label_w=1.15):
    n = len(items)
    step = h / max(n - 1, 1)
    line(slide, x + label_w + 0.10, y + 0.05, x + label_w + 0.10, y + h - 0.05, LINE, 1.5)
    for i, (label, title, body) in enumerate(items):
        cy = y + i * step
        tx(slide, label, x, cy - 0.02, label_w, 0.22, 8.5, GOLD, True)
        rect(slide, x + label_w + 0.04, cy + 0.05, 0.12, 0.12, GOLD, None, radius=0.5)
        tx(slide, title, x + label_w + 0.28, cy - 0.04, w - label_w - 0.28, 0.24, 10.5, TEXT, True)
        tx(slide, body, x + label_w + 0.28, cy + 0.22, w - label_w - 0.28, 0.42, 8.8, MUTED, False, spacing=1.05)


def gantt(slide, x, y, w, h, weeks, rows, colors=None):
    label_w = 1.55
    col_w = (w - label_w) / len(weeks)
    tx(slide, "", x, y, label_w, 0.2, 8, MUTED)
    for i, wk in enumerate(weeks):
        tx(slide, wk, x + label_w + i * col_w, y, col_w, 0.2, 8, MUTED, align=PP_ALIGN.CENTER)
    row_h = h / len(rows)
    for ri, (name, start, end, col) in enumerate(rows):
        cy = y + 0.28 + ri * row_h
        tx(slide, name, x, cy + 0.08, label_w - 0.08, 0.24, 9.5, TEXT, True)
        rect(slide, x + label_w, cy + 0.06, w - label_w, row_h - 0.12, WHITE)
        bx = x + label_w + start * col_w
        bw = (end - start) * col_w
        rect(slide, bx + 0.02, cy + 0.10, max(bw - 0.04, 0.05), row_h - 0.20, col, None, radius=0.15)

#!/usr/bin/env python3
"""把 01-04 存档 md 合并生成为单页展示 HTML（文档树侧边栏版式，与工作区其他项目一致）。
只支持本目录 md 实际用到的子集：标题/表格/列表/代码块/引用/粗体/行内码/链接/水平线。
"""
import html
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
DOCS = [
    ("导读", None),
    ("01 现状梳理：营销自动化资产盘点", "01-现状梳理-20261004.md"),
    ("02 架构设计：自动化营销组件服务（mkt-automation）", "02-架构设计-20261004.md"),
    ("03 渠道接入设计：Email / Reddit / LinkedIn", "03-渠道接入设计-20261004.md"),
    ("04 迁移路线与验证计划", "04-迁移路线-20261004.md"),
    ("05 产品方案：目标驱动与 MCP·CLI·Skill 三形态", "05-产品方案-目标驱动与三形态-20261004.md"),
    ("06 平台风控与账号限额（调研落档）", "06-平台风控与账号限额-20261004.md"),
    ("07 用户视角完善清单", "07-用户视角完善清单-20261004.md"),
]


def inline(s):
    s = html.escape(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
    return s


def convert(md):
    out, i, lines = [], 0, md.splitlines()
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            buf, i = [], i + 1
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(lines[i]); i += 1
            i += 1
            out.append("<pre><code>" + html.escape("\n".join(buf)) + "</code></pre>")
            continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            body = rows[1:] if set("".join(rows[1])) <= set("-: ") and len(rows) > 1 else rows
            if rows and set("".join(rows[0])) <= set("-: ") and len(rows) > 1:
                body = rows[1:]
            t = ["<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in body[0]) + "</tr></thead><tbody>"]
            for r in body[1:]:
                t.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
            t.append("</tbody></table>")
            out.append("".join(t))
            continue
        if ln.startswith("> "):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(lines[i].lstrip("> ")); i += 1
            out.append("<blockquote>" + "<br>".join(inline(x) for x in buf if x.strip()) + "</blockquote>")
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", ln)
        if m:
            out.append(f"<h{len(m.group(1)) + 1}>{inline(m.group(2))}</h{len(m.group(1)) + 1}>")
            i += 1
            continue
        if re.match(r"^(-{3,}|\*{3,})$", ln.strip()):
            out.append("<hr>"); i += 1; continue
        if re.match(r"^\s*[-*]\s+", ln):
            buf = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                buf.append(re.sub(r"^\s*[-*]\s+", "", lines[i])); i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in buf) + "</ul>")
            continue
        if re.match(r"^\s*\d+\.\s+", ln):
            buf = []
            while i < len(lines) and re.match(r"^\s*\d+\.\s+", lines[i]):
                buf.append(re.sub(r"^\s*\d+\.\s+", "", lines[i])); i += 1
            out.append('<ul class="num">' + "".join(f"<li>{inline(x)}</li>" for x in buf) + "</ul>")
            continue
        if ln.strip():
            buf = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||>|```|\s*[-*]\s|\s*\d+\.\s)", lines[i]):
                buf.append(lines[i]); i += 1
            out.append("<p>" + " ".join(inline(x) for x in buf) + "</p>")
            continue
        i += 1
    return "\n".join(out)


LEAD = """<p><strong>这个项目做什么</strong>：以 X/Twitter 自动化（x-ops-automation，CDP 驱动真实 Chrome 的开源仓库）为种子，收编邮件外联的已验证设施，抽象成一个<strong>独立、完整的自动化营销组件服务</strong>（mkt-automation），接入 Email、Reddit、LinkedIn，并升级为<strong>目标驱动</strong>：用户给平台+业务目标，系统出方案、找客群、多通道执行。</p>
<p><strong>交付了什么</strong>：五篇存档文档 + 本地 git 代码仓库。执行内核（六原语/写路径事务管道/四横切件）之上，新增规划层（plan.json 数据工件 + planlint 校验 + <strong>人审强制门禁</strong>）、客群层协议、通道显式抽象（api / browser-cdp / os-input 键鼠模拟 / protocol），以及同一内核的三种产品外壳：<strong>CLI（操作面）／Skill（agent 协议）／MCP（集成面，mcp-server 六工具）</strong>。</p>
<p><strong>一句话架构</strong>：agent 当参谋（出方案，产出可 lint 的数据工件）、内核当执行（守门禁——上限是内核属性，计划越权直接拒）、人当闸门（未经人审的 campaign 拒跑）。教训全部固化：449 空正文→回读校验硬闸；X 限流→节流表；LinkedIn 实测降级人工→半自动 Tier。</p>
<p><strong>验证等级诚实口径</strong>：41 项离线单测全绿；MCP stdio 冒烟通过（含"未经人审计划实跑被拒"）；email dry-run 与新 CLI（pause/report/contacts/check）冒烟通过。X=PROVEN（vendor）／Email=PORTED／Reddit·LinkedIn·os-input=UNVERIFIED（首跑人工盯）。最大未验证假设是规划质量——所以规划层做成 Skill（人审把关）而非全自动黑盒。</p>
<p><strong>06/07 两篇补充</strong>：06=平台风控与账号限额调研落档（X 官方限额页亲核：未验证档 50 原创+200 回复/日；代码预算一律低于官方上限）+ 风控信号第一响应 + 通道储备库 RESERVE×6（webdriver／rss-public／esp-api／mobile-appium／integration／semi-auto-ui）——<strong>降级用于"路不通"，不用于"绕风控"</strong>。07=用户视角四时刻卡点盘点：本轮已补 pause 总闸／report／contacts CLI／check 四渠道，最大剩余缺口=plan→queue 生成器与收件闭环接线。</p>"""

CSS = """:root{--bg:#f7f6f3;--panel:#ffffff;--ink:#26222b;--sub:#6b6570;--line:#e5e1dc;--accent:#2d6a4f;--accent-ink:#1d4d38}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans GB","Noto Sans CJK SC","Microsoft YaHei",sans-serif;background:var(--bg);color:var(--ink);line-height:1.75}
.layout{display:flex;min-height:100vh}
aside{width:290px;flex:none;background:var(--panel);border-right:1px solid var(--line);padding:24px 0;position:sticky;top:0;height:100vh;overflow:auto}
.brand{padding:0 20px 16px;border-bottom:1px solid var(--line);margin-bottom:12px}
.brand h1{font-size:16px;margin:0 0 4px;color:var(--accent-ink)}
.brand p{margin:0;font-size:12px;color:var(--sub)}
.search{padding:8px 20px 10px;border-bottom:1px solid var(--line)}
.search input{width:100%;padding:6px 10px;border:1px solid var(--line);border-radius:6px;font-size:12.5px;background:#faf9f8}
.search input:focus{outline:none;border-color:var(--accent)}
.qinfo{font-size:11px;color:var(--sub);padding:4px 2px 0;min-height:14px}
.tree-group{padding:14px 20px 6px;font-size:11px;letter-spacing:.12em;color:var(--sub)}
.tree-link{display:block;padding:7px 20px 7px 26px;color:var(--ink);text-decoration:none;font-size:13.5px;border-left:3px solid transparent}
.tree-link:hover{background:#f2f0ec}
.tree-link.active{border-left-color:var(--accent);color:var(--accent-ink);font-weight:600;background:#ecf3ef}
.tree-link.dim{display:none}
main{flex:1;padding:48px 56px;max-width:1020px}
.doc{display:none;animation:fade .25s ease}
.doc.show{display:block}
@keyframes fade{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
h2,h3,h4,h5{line-height:1.35}
h2{border-bottom:1px solid var(--line);padding-bottom:8px;margin-top:44px}
h3{margin-top:30px}
table{border-collapse:collapse;width:100%;margin:16px 0;font-size:13.5px;display:block;overflow-x:auto}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:#f2f0ec;font-weight:600}
blockquote{margin:12px 0;padding:8px 16px;border-left:3px solid var(--accent);background:#ecf3ef;color:#31463b}
code{background:#f2f0ec;padding:1px 5px;border-radius:4px;font-size:.9em}
pre code{display:block;padding:12px;overflow-x:auto;background:#f2f0ec}
hr{border:none;border-top:1px solid var(--line);margin:32px 0}
a{color:var(--accent-ink)}
ul.num{list-style:decimal;padding-left:24px}
ul{padding-left:24px}
@media(max-width:900px){aside{display:none}main{padding:24px}.doc{display:block}}"""

JS = """function show(i){document.querySelectorAll('.doc').forEach((d,k)=>d.classList.toggle('show',k===i));
document.querySelectorAll('.tree-link').forEach((a,k)=>a.classList.toggle('active',k===i));
window.scrollTo(0,0);}
function filterDocs(q){q=q.trim().toLowerCase();let n=0;
document.querySelectorAll('.tree-link').forEach(a=>{const hit=!q||a.textContent.toLowerCase().includes(q)||document.getElementById(a.getAttribute('href').slice(1)).textContent.toLowerCase().includes(q);a.classList.toggle('dim',!hit);if(hit)n++;});
document.getElementById('qinfo').textContent=q?n+' 篇命中':'';}"""

nav, sections = [], []
for idx, (title, fname) in enumerate(DOCS):
    nav.append(f'<a class="tree-link{" active" if idx == 0 else ""}" href="#doc{idx}" onclick="show({idx});return false;">{html.escape(title)}</a>')
    body = LEAD if fname is None else convert((BASE / fname).read_text(encoding="utf-8"))
    sections.append(f'<section class="doc{" show" if idx == 0 else ""}" id="doc{idx}">{body}</section>')

out = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>自动化营销组件 · 梳理与架构</title>
<style>{CSS}</style>
</head>
<body>
<div class="layout">
<aside>
  <div class="brand"><h1>自动化营销组件</h1><p>梳理与抽象 · mkt-automation<br>2026-10-04 · P0 交付<br>现状 / 架构 / 渠道 / 迁移路线</p></div>
  <div class="search"><input id="q" type="search" placeholder="搜索全文…" oninput="filterDocs(this.value)"><div id="qinfo" class="qinfo"></div></div>
  <div class="tree-group">文档</div>
  {chr(10).join(nav)}
</aside>
<main>
{chr(10).join(sections)}
</main>
</div>
<script>{JS}</script>
</body>
</html>
"""
(BASE / "自动化营销组件.html").write_text(out, encoding="utf-8")
print("written", BASE / "自动化营销组件.html", len(out), "bytes")

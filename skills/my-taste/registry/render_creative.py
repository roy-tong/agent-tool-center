#!/usr/bin/env python3
"""Render a free-form creative deck with My Taste tokens and motion assets.

This is the freeform counterpart to ``render_deck.py``:

* ``render_deck.py`` is the component renderer (standard path).
* ``render_creative.py`` accepts host-authored HTML per page, but reuses the
  My Taste theme tokens, motion CSS/JS and the same self-contained output
  contract. It does not turn free-form pages into components.

Brief schema: ``my-taste.creative-brief/1``.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCHEMA = "my-taste.creative-brief/1"
BRIEF_SCHEMAS = (SCHEMA, "my-voice.creative-brief/1")
CANVAS = {"width": 1600, "height": 900}

#: The six named themes in design/tokens.json and assets/themes.css.
NAMED_THEMES = (
    "executive-editorial",
    "venture-narrative",
    "product-minimalism",
    "technical-precision",
    "research-intelligence",
    "brand-keynote",
)

#: Old creative briefs used light/dark only. Keep them working, but resolve
#: them to the named theme that owns the same visual register.
THEME_ALIASES = {
    "light": "executive-editorial",
    "dark": "brand-keynote",
}


def normalize_theme(value: Any) -> str:
    """Resolve a theme name or a legacy light/dark alias to a named theme."""
    raw = str(value or "").strip().lower()
    if raw in THEME_ALIASES:
        return THEME_ALIASES[raw]
    return raw if raw in NAMED_THEMES else ""


def resolve_slide_theme(value: Any, fallback: str) -> str:
    """Keep legacy light/dark page overrides; resolve named themes to themselves."""
    raw = str(value or "").strip().lower()
    if raw in ("light", "dark"):
        return raw
    return normalize_theme(raw) or fallback


def _escape(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def _asset(name: str) -> str:
    path = ROOT / "assets" / name
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def validate_brief(brief: Any) -> List[str]:
    problems: List[str] = []
    if not isinstance(brief, dict):
        return ["brief must be an object"]
    if brief.get("schema") not in BRIEF_SCHEMAS:
        problems.append("schema must be %s" % SCHEMA)
    declared_theme = brief.get("theme")
    if declared_theme not in (None, "") and not normalize_theme(declared_theme):
        problems.append("theme must be one of %s (or light/dark)" % ", ".join(NAMED_THEMES))
    slides = brief.get("slides")
    if not isinstance(slides, list) or not slides:
        problems.append("slides must be a non-empty list")
        return problems
    for index, slide in enumerate(slides, start=1):
        if not isinstance(slide, dict):
            problems.append("第 %d 页不是对象" % index)
            continue
        if not isinstance(slide.get("html"), str) or not slide["html"].strip():
            problems.append("第 %d 页缺少 html" % index)
        page_theme = slide.get("theme")
        if page_theme not in (None, "") and not normalize_theme(page_theme):
            problems.append("第 %d 页 theme 必须是命名主题或 light/dark" % index)
    return problems


def base_css() -> str:
    return """
html,body{margin:0;height:100%;background:#0d0f0e;color:#f5f3ec;overflow:hidden;
  font-family:var(--font-sans,system-ui,-apple-system,"PingFang SC",sans-serif)}
.deck-stage{position:absolute;left:50%;top:50%;width:1600px;height:900px;
  transform:translate(-50%,-50%) scale(var(--deck-zoom,1));transform-origin:center center;
  background:var(--bg);overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.35)}
.slide{position:absolute;inset:0;box-sizing:border-box;overflow:hidden;display:none;
  padding:64px 72px;background:var(--bg);color:var(--ink)}
.slide[data-active="true"]{display:block}
.slide[data-theme="dark"]{background:#0d0f0e;color:#f5f3ec}
.slide[data-theme="light"]{background:#f6f2e9;color:#17251d}
.slide h1,.slide h2,.slide h3,.slide p,.slide li{max-width:100%}
.slide img{max-width:100%;height:auto}
.deck-counter{position:fixed;right:18px;bottom:14px;z-index:20;font:12px/1 var(--font-mono,monospace);
  letter-spacing:.08em;color:rgba(245,243,236,.55)}
.deck-hint{position:fixed;left:18px;bottom:14px;z-index:20;font:12px/1 var(--font-mono,monospace);
  letter-spacing:.08em;color:rgba(245,243,236,.35)}
@media print{
  html,body{background:#fff;overflow:visible}
  .deck-stage{position:static;transform:none;width:1600px;height:auto;box-shadow:none}
  .slide{position:relative;display:block!important;page-break-after:always;width:1600px;height:900px}
  .deck-counter,.deck-hint{display:none}
}
"""


def measure_js() -> str:
    return r"""
(function(){
  var stage=document.querySelector('.deck-stage');
  var slides=[].slice.call(document.querySelectorAll('.slide'));
  if(!stage||!slides.length)return;
  function median(values){
    var rows=values.filter(function(v){return typeof v==='number'&&isFinite(v)&&v>0;}).sort(function(a,b){return a-b;});
    if(!rows.length)return null;
    return rows[Math.floor(rows.length/2)];
  }
  function contentBox(slide){
    var sr=slide.getBoundingClientRect();
    var sw=sr.width||slide.offsetWidth||1600,sh=sr.height||slide.offsetHeight||900;
    var left=Infinity,top=Infinity,right=-Infinity,bottom=-Infinity,found=false;
    var marked=slide.querySelectorAll('[data-measure]');
    var nodes=marked.length?marked:slide.querySelectorAll('*');
    for(var i=0;i<nodes.length;i++){
      var el=nodes[i];
      if(el.closest('.footer,.slide-footer,footer,.deck-counter,.deck-hint,nav'))continue;
      if(!marked.length&&el.querySelector('.footer,.slide-footer,footer'))continue;
      var r=el.getBoundingClientRect();
      if(r.width<2||r.height<2)continue;
      found=true;
      left=Math.min(left,r.left);top=Math.min(top,r.top);
      right=Math.max(right,r.right);bottom=Math.max(bottom,r.bottom);
    }
    if(!found)return null;
    return {x:(left-sr.left)/sw,y:(top-sr.top)/sh,
      w:(right-left)/sw,h:(bottom-top)/sh};
  }
  function measure(){
    var base=stage.getBoundingClientRect();
    var rows=slides.map(function(slide,index){
      var prevDisplay=slide.style.display,prevVisibility=slide.style.visibility;
      slide.style.display='block';slide.style.visibility='hidden';
      var text=(slide.textContent||'').trim();
      var nodes=slide.querySelectorAll('p,li,.body,.lead,.copy,.text');
      var sizes=[];
      for(var i=0;i<nodes.length;i++){
        var px=parseFloat(window.getComputedStyle(nodes[i]).fontSize||'0');
        if(px)sizes.push(px);
      }
      var footer=slide.querySelector('.footer,.slide-footer,footer');
      var fr=footer?footer.getBoundingClientRect():null;
      var box=contentBox(slide);
      var row={
        index:index+1,
        title:(slide.querySelector('h1,h2,h3')||{}).textContent||'',
        text_chars:text.length,
        body_font_px:median(sizes),
        overflow:slide.scrollHeight>slide.clientHeight+2||slide.scrollWidth>slide.clientWidth+2,
        footer_top:footer?(footer.getBoundingClientRect().top-slide.getBoundingClientRect().top)/(slide.getBoundingClientRect().height||900):null,
        geometry:box,
        fill:box?box.h:null,
        regions:{left:box?box.w:null,right:null},
        card_gap:null,
        broken_media:slide.querySelectorAll('img').length?0:0
      };
      slide.style.display=prevDisplay;slide.style.visibility=prevVisibility;
      return row;
    });
    window.__deckLayout=rows;
    try{document.documentElement.setAttribute('data-deck-layout',JSON.stringify(rows));}catch(e){}
  }
  window.addEventListener('load',measure);
  if(document.fonts&&document.fonts.ready&&document.fonts.ready.then)document.fonts.ready.then(measure);
  window.__measureCreativeDeck=measure;
})();
"""


def nav_js() -> str:
    return r"""
(function(){
  var stage=document.querySelector('.deck-stage');
  var slides=[].slice.call(document.querySelectorAll('.slide'));
  var counter=document.querySelector('.deck-counter');
  var total=slides.length,current=0;
  function fit(){
    if(!stage)return;
    var scale=Math.min(window.innerWidth/1600,window.innerHeight/900);
    stage.style.setProperty('--deck-zoom',String(scale));
  }
  function show(next){
    current=Math.max(0,Math.min(total-1,next));
    slides.forEach(function(slide,index){slide.setAttribute('data-active',index===current?'true':'false');});
    if(counter)counter.textContent=(current+1)+' / '+total;
    if(slides[current].hasAttribute('data-motion'))slides[current].classList.add('is-in');
    if(window.DeckMotion&&window.DeckMotion.revealSlide)window.DeckMotion.revealSlide(slides[current]);
    try{history.replaceState(null,'',current?'#p='+(current+1):location.pathname+location.search);}catch(e){}
    if(window.__measureCreativeDeck)setTimeout(window.__measureCreativeDeck,60);
  }
  var staticMode=/[?&]static=1/.test(location.search);
  var reduced=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(!staticMode&&!reduced)document.documentElement.classList.add('motion-ready');
  window.addEventListener('resize',fit);fit();
  window.addEventListener('keydown',function(event){
    var key=event.key;
    if(key==='ArrowRight'||key==='PageDown'||key===' '){event.preventDefault();show(current+1);}
    else if(key==='ArrowLeft'||key==='PageUp'){event.preventDefault();show(current-1);}
    else if(key==='Home'){show(0);}
    else if(key==='End'){show(total-1);}
  });
  var match=/p=(\d+)/.exec(location.hash);
  show(match?parseInt(match[1],10)-1:0);
})();
"""


def render_creative(brief: Dict[str, Any]) -> str:
    problems = validate_brief(brief)
    if problems:
        raise ValueError("；".join(problems))
    title = str(brief.get("title") or "Creative Deck")
    lang = str(brief.get("lang") or "zh-CN")
    theme = normalize_theme(brief.get("theme")) or "brand-keynote"
    slides = brief.get("slides") or []
    sections = []
    for index, slide in enumerate(slides, start=1):
        body = str(slide.get("html") or "")
        slide_theme = resolve_slide_theme(slide.get("theme"), theme)
        motion = str(slide.get("motion") or brief.get("motion") or "reveal")
        attrs = []
        if "data-motion=" not in body:
            attrs.append('data-motion="%s"' % _escape(motion))
        sections.append(
            '<section class="slide" data-index="%d" data-theme="%s" data-active="%s" %s>%s</section>'
            % (index, _escape(slide_theme), "true" if index == 1 else "false", " ".join(attrs), body)
        )
    custom_css = str(brief.get("css") or "")
    return f"""<!doctype html>
<html lang="{_escape(lang)}" data-theme="{_escape(theme)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_escape(title)}</title>
<style>
{_asset("themes.css")}
{_asset("motion.css")}
{base_css()}
{custom_css}
</style>
</head>
<body>
<main class="deck-stage" aria-label="{_escape(title)}">
{''.join(sections)}
</main>
<div class="deck-counter">1 / {len(slides)}</div>
<div class="deck-hint">← / → · Space · Home / End</div>
<script>
{_asset("motion.js")}
{measure_js()}
{nav_js()}
</script>
</body>
</html>
"""


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--brief", required=True, help="my-taste.creative-brief/1 JSON")
    parser.add_argument("--out", default="creative.html")
    parser.add_argument("--manifest-out", default="", help="write a render manifest JSON")
    parser.add_argument("--theme", default="", help="override the brief theme")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    path = Path(args.brief).expanduser()
    brief = json.loads(path.read_text(encoding="utf-8"))
    if args.theme:
        brief = dict(brief, theme=args.theme)
    problems = validate_brief(brief)
    if args.check:
        payload = {"ok": not problems, "problems": problems}
        print(json.dumps(payload, ensure_ascii=False, indent=2) if args.json
              else ("OK" if not problems else "\n".join("- " + item for item in problems)))
        return 0 if not problems else 1
    if problems:
        print("creative brief 校验失败：", file=sys.stderr)
        for item in problems:
            print("- " + item, file=sys.stderr)
        return 2
    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_creative(brief), encoding="utf-8")
    theme = normalize_theme(brief.get("theme")) or "brand-keynote"
    if args.manifest_out:
        manifest = Path(args.manifest_out).expanduser().resolve()
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps({
            "schema": "my-taste.creative-manifest/1",
            "title": str(brief.get("title") or ""),
            "theme": theme,
            "slide_count": len(brief.get("slides") or []),
            "components": [None for _ in brief.get("slides") or []],
            "page_modes": ["custom" for _ in brief.get("slides") or []],
            "html": str(out),
            "generated_at": str(brief.get("date") or ""),
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    result = {"ok": True, "html": str(out), "slides": len(brief.get("slides") or []),
              "bytes": out.stat().st_size, "theme": theme}
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json
          else "已生成 %s（%d 页，%d KB）" % (out, result["slides"], result["bytes"] // 1024))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

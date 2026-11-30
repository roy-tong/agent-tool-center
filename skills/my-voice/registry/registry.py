#!/usr/bin/env python3
"""Presentation component registry CLI.

Commands:
    python3 registry/registry.py list
    python3 registry/registry.py show finance.metric-trend
    python3 registry/registry.py build
    python3 registry/registry.py validate
    python3 registry/registry.py render all --out /tmp/components --format png
    python3 registry/registry.py check-brief registry/examples/sample-deck.json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from components import RENDERERS, render  # noqa: E402
import render_deck  # noqa: E402

INDEX_PATH = HERE / "index.json"
SAMPLES_PATH = HERE / "sample-data.json"
ID_RE = re.compile(r"^[a-z][a-z0-9-]*(\.[a-z0-9-]+)+$")
CATEGORIES = {"brand", "evidence", "finance", "product", "workflow", "roadmap", "strategy"}
STATUSES = {"supported", "partial", "unverified"}


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_index() -> Dict[str, Any]:
    return load_json(INDEX_PATH)


def load_samples() -> Dict[str, Any]:
    return load_json(SAMPLES_PATH).get("samples", {})


def slug(component_id: str) -> str:
    return component_id.replace(".", "-")


def component_path(component: Dict[str, Any]) -> Path:
    return HERE / str(component["implementation"]["file"])


def by_id(index: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {item["id"]: item for item in index.get("components", [])}


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------


def validate() -> List[str]:
    problems: List[str] = []
    index = load_index()
    samples = load_samples()
    if index.get("schema") != "my-voice.presentation-registry/1":
        problems.append("index.json schema 不是 my-voice.presentation-registry/1")
    canvas = index.get("canvas") or {}
    if canvas.get("width") != 1600 or canvas.get("height") != 900:
        problems.append("画布必须是 1600×900")
    tokens_path = ROOT / "design" / "tokens.json"
    if tokens_path.exists():
        tokens = load_json(tokens_path)
        token_themes = set((tokens.get("color") or {}).get("themes", {}).keys())
        if set(index.get("themes") or []) != token_themes:
            problems.append("index.themes 与 design/tokens.json 主题不一致")
    else:
        problems.append("缺少 design/tokens.json")
    if not (HERE / "components.css").exists():
        problems.append("缺少 registry/components.css")

    seen_ids: set[str] = set()
    seen_files: set[str] = set()
    components = index.get("components") or []
    if len(components) < 8:
        problems.append("首批组件少于 8 个")
    for item in components:
        cid = str(item.get("id") or "")
        if not ID_RE.match(cid):
            problems.append(f"组件 ID 不合法：{cid!r}")
        if cid in seen_ids:
            problems.append(f"组件 ID 重复：{cid}")
        seen_ids.add(cid)
        if cid not in RENDERERS:
            problems.append(f"缺少渲染器：{cid}")
        for key in ("category", "title", "purpose", "suitable_for", "inputs", "implementation", "motion", "export", "constraints"):
            if not item.get(key):
                problems.append(f"{cid} 缺少字段 {key}")
        if item.get("category") not in CATEGORIES:
            problems.append(f"{cid} category 不合法：{item.get('category')}")
        impl = item.get("implementation") or {}
        file_value = str(impl.get("file") or "")
        if not file_value.startswith("components/"):
            problems.append(f"{cid} implementation.file 必须在 components/ 下")
        if file_value in seen_files:
            problems.append(f"{cid} implementation.file 重复")
        seen_files.add(file_value)
        if not component_path(item).exists():
            problems.append(f"{cid} 参考实现不存在：{file_value}（先运行 build）")
        dependencies = impl.get("dependencies") or []
        if dependencies:
            problems.append(f"{cid} 首批组件不引入外部依赖：{dependencies}")
        inputs = item.get("inputs") or {}
        required = inputs.get("required") or []
        optional = inputs.get("optional") or []
        if not isinstance(required, list) or not required:
            problems.append(f"{cid} 缺少 required inputs")
        sample = samples.get(cid)
        if not isinstance(sample, dict):
            problems.append(f"{cid} 缺少 sample-data")
            continue
        for key in required:
            if key not in sample:
                problems.append(f"{cid} 样例缺少必填输入 {key}")
        for key in sample:
            if key not in required and key not in optional:
                problems.append(f"{cid} 样例包含未声明输入 {key}")
        for fact in sample.get("facts") or []:
            if isinstance(fact, dict) and fact.get("status") not in STATUSES:
                problems.append(f"{cid} fact.status 不合法：{fact.get('status')}")
        if cid == "strategy.decision-matrix":
            if not sample.get("matrix") and not sample.get("cells"):
                problems.append(f"{cid} 样例需要 matrix 或 cells")
        if cid == "finance.metric-trend":
            series = sample.get("series") or {}
            values = series.get("values") or []
            if len(values) < 2:
                problems.append(f"{cid} series 至少两个数据点")
    for cid in samples:
        if cid not in seen_ids:
            problems.append(f"sample-data 中有未注册组件：{cid}")
    return problems


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------


def single_page(component_id: str, sample: Dict[str, Any], title: str) -> str:
    slide = render(
        component_id,
        dict(sample),
        page=1,
        total=1,
        deck={"brand": "MY VOICE / COMPONENT LAB", "title": title},
    )
    return f"""<!doctype html>
<html lang="zh-CN" data-theme="executive-editorial">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · {component_id}</title>
<link rel="stylesheet" href="../../assets/themes.css">
<link rel="stylesheet" href="../../assets/deck.css">
<link rel="stylesheet" href="../components.css">
<link rel="stylesheet" href="../../assets/motion.css">
</head>
<body class="single">
{slide}
<script src="../../assets/deck.js"></script>
<script src="../../assets/motion.js"></script>
</body>
</html>
"""


def gallery(index: Dict[str, Any]) -> str:
    frames = []
    for number, item in enumerate(index.get("components", []), start=1):
        cid = item["id"]
        frames.append(
            '<figure class="frame">'
            f'<figcaption class="frame-label"><span>{number:02d} · {item["category"]} / {item["title"]}</span>'
            f'<span>{cid}</span></figcaption>'
            f'<div class="frame-view"><iframe src="components/{slug(cid)}.html?theme=executive-editorial" title="{cid}"></iframe></div>'
            "</figure>"
        )
    themes = [
        ("executive-editorial", "Executive"),
        ("venture-narrative", "Venture"),
        ("product-minimalism", "Product"),
        ("technical-precision", "Technical"),
        ("research-intelligence", "Research"),
        ("brand-keynote", "Keynote"),
    ]
    buttons = "".join(
        f'<button class="btn{" is-active" if index == 0 else ""}" data-theme="{theme}">{label}</button>'
        for index, (theme, label) in enumerate(themes)
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>my-voice presentation components</title>
<link rel="stylesheet" href="../assets/themes.css">
<link rel="stylesheet" href="../assets/deck.css">
</head>
<body class="gallery">
<header class="preview-head">
  <div>
    <h1>my-voice presentation components</h1>
    <p>9 个业务语义组件 · 1600×900 · 样例内容仅用于版式演示，交付前替换。点主题切换全部预览；动效预览加 <code>?motion=1</code>。</p>
  </div>
  <div class="toolbar" id="themes">{buttons}</div>
</header>
<div class="gallery-grid" id="grid">
{''.join(frames)}
</div>
<script>
  const buttons = document.querySelectorAll('#themes .btn');
  const views = document.querySelectorAll('.frame-view');
  const fit = () => views.forEach((view) => view.style.setProperty('--frame-scale', String(view.clientWidth / 1600)));
  buttons.forEach((button) => button.addEventListener('click', () => {{
    buttons.forEach((item) => item.classList.toggle('is-active', item === button));
    const theme = button.dataset.theme;
    document.querySelectorAll('.frame-view iframe').forEach((frame) => {{
      const url = new URL(frame.src, window.location.href);
      url.searchParams.set('theme', theme);
      frame.src = url.toString();
    }});
  }}));
  window.addEventListener('resize', fit);
  fit();
</script>
</body>
</html>
"""


def sample_brief(samples: Dict[str, Any]) -> Dict[str, Any]:
    order = [
        "brand.hero-statement",
        "evidence.fact-grid",
        "workflow.animated-flow",
        "strategy.decision-matrix",
        "roadmap.milestone-story",
    ]
    slides = [
        {
            "component": cid,
            "data": dict(samples[cid]),
            "notes": "示例页；正式交付前替换内容并核对来源。",
        }
        for cid in order
        if cid in samples
    ]
    return {
        "schema": "my-voice.deck-brief/1",
        "id": "sample-deck",
        "title": "从信号到成稿：内容生产链的五页样本",
        "subtitle": "用于验证组件组合、主题切换和静态导出，不是可交付 deck。",
        "theme": "executive-editorial",
        "brand": "MY VOICE / COMPONENT LAB",
        "audience": "内部设计验证",
        "date": "2026-11-30",
        "slides": slides,
    }


def build() -> None:
    index = load_index()
    samples = load_samples()
    for item in index.get("components", []):
        cid = item["id"]
        sample = samples.get(cid)
        if not isinstance(sample, dict):
            raise SystemExit(f"缺少样例：{cid}")
        target = component_path(item)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(single_page(cid, sample, item["title"]), encoding="utf-8")
    (HERE / "gallery.html").write_text(gallery(index), encoding="utf-8")
    examples = HERE / "examples"
    examples.mkdir(exist_ok=True)
    brief = sample_brief(samples)
    (examples / "sample-deck.json").write_text(
        json.dumps(brief, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (examples / "sample-deck.html").write_text(
        render_deck.render_deck(brief), encoding="utf-8"
    )
    print(f"Built {len(index.get('components', []))} components -> {HERE / 'components'}")
    print(f"Gallery -> {HERE / 'gallery.html'}")
    print(f"Sample deck -> {examples / 'sample-deck.html'}")


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------


def cmd_list(args: argparse.Namespace) -> int:
    index = load_index()
    rows = [
        item for item in index.get("components", [])
        if not args.category or item.get("category") == args.category
    ]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    for item in rows:
        print(f"{item['id']:<32} {item['category']:<10} {item['title']}")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    index = load_index()
    samples = load_samples()
    item = by_id(index).get(args.component)
    if not item:
        print(f"未知组件：{args.component}", file=sys.stderr)
        return 2
    payload = {"component": item, "sample": samples.get(args.component)}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"{item['id']} · {item['title']} · {item['category']}")
        print(f"用途：{item['purpose']}")
        print(f"适用：{', '.join(item.get('suitable_for') or [])}")
        print(f"必填：{', '.join((item.get('inputs') or {}).get('required') or [])}")
        print(f"选填：{', '.join((item.get('inputs') or {}).get('optional') or [])}")
        print(f"文件：{item['implementation']['file']}")
        print("约束：")
        for constraint in item.get("constraints") or []:
            print(f"  - {constraint}")
    return 0


def cmd_validate(_: argparse.Namespace) -> int:
    problems = validate()
    if problems:
        print(f"FAIL · {len(problems)} 个问题")
        for item in problems:
            print(f"  - {item}")
        return 1
    index = load_index()
    print(f"OK · {len(index.get('components', []))} 个组件 · 合同、样例与参考实现一致")
    return 0


def cmd_build(_: argparse.Namespace) -> int:
    build()
    return cmd_validate(argparse.Namespace())


def cmd_render(args: argparse.Namespace) -> int:
    index = load_index()
    mapping = by_id(index)
    if args.component == "all":
        targets = [HERE / "components"]
    else:
        item = mapping.get(args.component)
        if not item:
            print(f"未知组件：{args.component}", file=sys.stderr)
            return 2
        targets = [component_path(item)]
    cmd = [
        sys.executable,
        str(ROOT / "assets" / "render.py"),
        *[str(path) for path in targets],
        "--out",
        str(Path(args.out).expanduser()),
    ]
    if args.format:
        cmd.extend(["--format", args.format])
    if args.theme:
        cmd.extend(["--theme", args.theme])
    if args.audit:
        cmd.append("--audit")
    return subprocess.call(cmd)


def cmd_check_brief(args: argparse.Namespace) -> int:
    path = Path(args.brief).expanduser().resolve()
    brief = load_json(path)
    problems = render_deck.validate_brief(brief)
    index = by_id(load_index())
    for number, slide in enumerate(brief.get("slides") or [], start=1):
        if not isinstance(slide, dict):
            continue
        item = index.get(slide.get("component"))
        if not item:
            continue
        required = (item.get("inputs") or {}).get("required") or []
        data = slide.get("data") or {}
        for key in required:
            if key not in data:
                problems.append(f"第 {number} 页 {item['id']} 缺少必填输入 {key}")
    if problems:
        print(f"FAIL · {len(problems)} 个问题")
        for item in problems:
            print(f"  - {item}")
        return 1
    print(f"OK · {len(brief.get('slides') or [])} 页 · 组件与必填输入齐全")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    list_cmd = sub.add_parser("list", help="列出组件")
    list_cmd.add_argument("--category")
    list_cmd.add_argument("--json", action="store_true")
    list_cmd.set_defaults(func=cmd_list)

    show = sub.add_parser("show", help="查看组件合同与样例")
    show.add_argument("component")
    show.add_argument("--json", action="store_true")
    show.set_defaults(func=cmd_show)

    validate_cmd = sub.add_parser("validate", help="校验合同、样例与参考实现")
    validate_cmd.set_defaults(func=cmd_validate)

    build_cmd = sub.add_parser("build", help="生成参考实现、画廊和示例 deck")
    build_cmd.set_defaults(func=cmd_build)

    render_cmd = sub.add_parser("render", help="用本机 Chrome 渲染 PNG/PDF")
    render_cmd.add_argument("component", help="组件 ID 或 all")
    render_cmd.add_argument("--out", default="registry/rendered")
    render_cmd.add_argument("--format", choices=["png", "pdf"], default="png")
    render_cmd.add_argument("--theme")
    render_cmd.add_argument("--audit", action="store_true")
    render_cmd.set_defaults(func=cmd_render)

    check = sub.add_parser("check-brief", help="校验 deck brief")
    check.add_argument("brief")
    check.set_defaults(func=cmd_check_brief)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

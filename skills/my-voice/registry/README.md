# Presentation Component Registry

Business-semantic components for My Voice decks. This is the layer between a deck
brief and the visual system: an agent selects a component by business meaning,
fills its declared inputs, and gets a 1600×900 slide that already follows the
theme tokens and export rules.

> **This is a toolbox, not the starting point.** A complete deck starts with
> [Creative Direction](../references/creative-direction.md): business
> proposition, real visual references, concept, motif and page modes. Only then
> choose or modify a component. Key pages (cover, brand statement, product hero,
> core mechanism) may be custom HTML/CSS/SVG and need no component at all.

It is not a React/Vue component marketplace. The first batch is deliberately
small, static and dependency-free so it can be rendered offline, printed and
audited on this machine. External libraries from the frontend ecosystem are
research references, not runtime dependencies yet.

## Why this exists

Generating every page from scratch makes the agent re-invent layout, chart and
motion decisions, and it makes decks drift between pages. A registry changes the
unit of work:

- The contract says what the component is for, what it needs, and what it must
  never do.
- The implementation is a reference HTML/CSS/SVG slide, not a screenshot.
- The sample data is explicitly placeholder content, never a finished claim.
- The deck renderer composes selected components into one portable HTML file.

## Files

| Path | Purpose |
| --- | --- |
| `index.json` | Machine-readable contracts: id, category, purpose, inputs, motion, export degradation, constraints |
| `sample-data.json` | Placeholder data for every component; all numbers and companies are examples |
| `components.py` | Standard-library render functions, one per component |
| `components.css` | Component styles; only theme tokens, no new hard-coded palette |
| `render_deck.py` | Standard deck brief → one self-contained HTML file (inlined CSS/JS) |
| `render_creative.py` | Free-form creative brief → one self-contained HTML file; reuses themes/motion, does not force components |
| `registry.py` | CLI: list, show, build, validate, render, check-brief |
| `components/` | Generated single-slide reference HTML |
| `gallery.html` | Generated catalog with theme switcher |
| `examples/` | Generated 5-slide sample deck and brief |
| `tests/` | Contract, render and brief tests; includes `test_render_creative.py` |

## Commands

```bash
# list and inspect
python3 registry/registry.py list
python3 registry/registry.py show finance.metric-trend

# regenerate reference HTML, gallery and sample deck
python3 registry/registry.py build
python3 registry/registry.py validate

# geometry + accessibility audit through local Chrome
python3 assets/render.py registry/components --audit

# render PNGs or a PDF
python3 registry/registry.py render all --out /tmp/components --format png
python3 registry/registry.py render all --out /tmp/components --format pdf

# validate a deck brief before rendering
python3 registry/registry.py check-brief registry/examples/sample-deck.json
python3 registry/render_deck.py --brief registry/examples/sample-deck.json --out /tmp/deck.html
```

## Free-form creative deck

`render_deck.py` is the standard path: business-semantic components. `render_creative.py` is the free-form path: the host authors each page in HTML/CSS/SVG, while My Voice supplies the theme tokens, motion CSS/JS and a self-contained output contract. It does not replace the component renderer and does not turn free-form pages into components.

```bash
python3 registry/render_creative.py --brief creative.json --out deck.html --json
python3 registry/render_creative.py --brief creative.json --check
```

Brief schema: `my-voice.creative-brief/1` with `title`, `theme`, optional `css`, `motion`, and `slides[]` where each slide has `html`, optional `theme`/`motion`/`notes`.

Measurement contract: mark the content region with `data-measure` so the runtime can exclude footers and decorative layers; `window.__deckLayout` reports per-page `text_chars`, `body_font_px`, `geometry`, `fill`, `footer_top`, `overflow` and `broken_media`. A free-form deck without `data-measure` falls back to measuring all non-footer elements.

Keep the two paths distinct: standard decks for high-density, repeatable, PPTX/PDF-oriented work; free-form for brand, launch, portfolio and motion-led pages. Renderer identity is an engineering record, not a quality score.

## Deck brief

```json
{
  "schema": "my-voice.deck-brief/1",
  "id": "deck-001",
  "title": "从信号到成稿",
  "subtitle": "内容生产链的五页样本",
  "theme": "executive-editorial",
  "brand": "FOLOVO",
  "audience": "管理层",
  "date": "2026-11-30",
  "slides": [
    {
      "component": "brand.hero-statement",
      "data": { "eyebrow": "FOLOVO", "statement": "……" },
      "notes": "开场只讲一句判断。"
    }
  ]
}
```

`render_deck.py` inlines `themes.css`, `deck.css`, `components.css`, `motion.css`,
`deck.js` and `motion.js`. The output opens directly from disk and prints without
a server. It is not a Slidev project; there is no Vue runtime and no build step.

## First batch (9)

| Component | Category | Use it for |
| --- | --- | --- |
| `brand.hero-statement` | brand | Cover, vision, core proposition, closing |
| `evidence.fact-grid` | evidence | Four to six facts with evidence IDs, sources and gaps |
| `finance.metric-trend` | finance | KPIs plus one same-basis trend line |
| `product.business-bento` | product | Portfolio, capability map, business model |
| `workflow.animated-flow` | workflow | Agent pipeline, operating model, content chain |
| `product.walkthrough` | product | Product UI and operation walkthrough |
| `roadmap.milestone-story` | roadmap | Stages with exit criteria |
| `strategy.decision-matrix` | strategy | Options, criteria, recommendation and trade-off |
| `product.exploded-view` | product | Conceptual hardware or system structure |

The 60-component target in the research note is still the long-term scope. The
first batch covers the pages that appear in management reviews, BPs, product
plans and evidence-led content decks; it does not yet cover every chart family,
3D, video or interactive drill-down.

## Page modes and composition variants

Use the registry differently by page task:

| Mode | Use it for | How |
| --- | --- | --- |
| **Custom** | Cover, brand statement, product hero, core mechanism | Free HTML/CSS/SVG; no component required |
| **Composition** | Business logic, product plan, workflow, comparison | Pick a component, then change its composition and hierarchy |
| **Standard** | Finance, operations, tables, appendix | Stable charts/tables; accuracy and editability first |

A complete business deck should have at least one Custom page and one
Composition page; Standard pages should not exceed 40%. Do not force every page
through the registry.

Three components expose a hierarchy variant:

- `evidence.fact-grid` with `variant: "lead"` — first fact becomes a full-width
  lead, the rest become supporting evidence.
- `workflow.animated-flow` with `variant: "focus"` — the active step gets more
  width; use it for the step that carries the argument.
- `product.business-bento` with `variant: "hero"` — the first item becomes a
  full-width hero, the rest become supporting modules.

Variants create hierarchy; they are not decoration. If the business content has
no clear lead, do not fake one with a larger card.

## Contract rules

A component contract must declare:

- `id` in `category.name` form and a stable implementation file.
- `purpose` and `suitable_for`, written in business language.
- `inputs.required` and `inputs.optional`; sample data must match exactly.
- `motion` with a presenter trigger and a static fallback.
- `export` degradation for HTML, PDF and PPTX.
- `constraints` that prevent fabricated evidence, missing units or misleading
  animation.

`python3 registry/registry.py validate` checks these rules, the theme list
against `design/tokens.json`, sample completeness and generated file existence.

## Adding a component

1. Add the contract to `index.json`.
2. Add placeholder data to `sample-data.json`.
3. Add a renderer to `components.py` and register it in `RENDERERS`.
4. Add only component-specific structure to `components.css`; use theme tokens.
5. Run `build`, `validate`, `assets/render.py --audit`, and inspect the PNG.
6. Add or update the test that renders every registered component.

Do not add a component that only looks good with one theme. Do not use a
component to hide a missing source, a missing unit or an unresolved gap.

## External library policy

The research note lists Magic UI, Aceternity UI, Inspira UI, Vue Bits, Motion for
Vue, AntV Infographic, ECharts and Codrops. None is integrated in this batch.

| Candidate | Status | Why not yet |
| --- | --- | --- |
| AntV Infographic | P0 research candidate | Needs a real syntax/license review and a renderer adapter; no Node runtime here |
| Inspira UI / Vue Bits | P0 research candidate | Vue/Slidev compatibility must be tested in a project with Node |
| Motion for Vue | P0 research candidate | Shared-element transitions need a working Slidev project and export test |
| ECharts | P1 research candidate | Native chart state and static fallback need a data contract; the current SVG charts are enough for the first batch |
| Codrops / GSAP recipes | Reference only | Recipes must be reduced to a presenter-triggered, printable state before use |

The rule is: do not add a dependency that cannot be rendered, audited and
exported on the delivery machine. A component may reference an external library
only after its license, version, static fallback and PPTX degradation are
recorded in the contract.

## Browser QA with WebBridge

Static Chrome screenshots are the minimum. For a real browser check without
popping windows, use the user's Chrome through WebBridge in a background tab:

```bash
# serve the registry locally
python3 -m http.server 8765 --bind 127.0.0.1

# open a background tab in the user's Chrome (one session per task)
# action=navigate, newTab=true, group_title="My Voice 组件验收"
# action=evaluate -> check slide count, dimensions, data-deck-scale
# action=screenshot -> /tmp/myvoice-deck.png
# action=save_as_pdf -> /tmp/myvoice-deck.pdf
# action=finish_browser_work with the returned workId
```

The deck auto-fits the browser window on screen through `deck.js`; print and PDF
keep the original 1600×900 canvas. Do not use `close_tab` on a tab the user was
already viewing. When the task is done, finish the browser segment with the
returned `workId`; ordinary task tabs close, user tabs and handoff pages stay.

## Boundaries

- Sample content is not a deliverable. Replace every number, company, date and
  conclusion before showing the deck outside the design review.
- HTML motion is a reference implementation, not a presentation engine. Complex
  shared-element transitions still belong in Slidev or reveal.js after a real
  compatibility test.
- PPTX export does not preserve the HTML animation. Each component declares a
  static fallback; a deck must state whether the PPTX is image-based or rebuilt.
- The registry does not replace `deck-design` for PPTX geometry or `deck-visual-qa`
  for the final review. It is the selection and composition layer between them.

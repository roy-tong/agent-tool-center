from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import components  # noqa: E402
import registry  # noqa: E402
import render_deck  # noqa: E402


class RegistryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        registry.build()

    def test_index_and_samples_are_complete(self) -> None:
        index = registry.load_index()
        samples = registry.load_samples()
        self.assertEqual(index["schema"], "my-taste.presentation-registry/1")
        self.assertGreaterEqual(len(index["components"]), 9)
        for item in index["components"]:
            self.assertIn(item["id"], samples)
            self.assertIn(item["id"], components.RENDERERS)
            self.assertTrue((HERE / item["implementation"]["file"]).exists())

    def test_every_component_renders_1600x900(self) -> None:
        index = registry.load_index()
        samples = registry.load_samples()
        for item in index["components"]:
            with self.subTest(component=item["id"]):
                html = components.render(
                    item["id"],
                    samples[item["id"]],
                    page=1,
                    total=1,
                    deck={"brand": "TEST"},
                )
                self.assertIn('class="slide', html)
                self.assertNotIn("<script", html.lower())
                self.assertNotIn("http://", html)
                self.assertNotIn("https://", html)

    def test_sample_brief_renders_and_validates(self) -> None:
        brief = registry.sample_brief(registry.load_samples())
        self.assertEqual(render_deck.validate_brief(brief), [])
        html = render_deck.render_deck(brief)
        self.assertEqual(html.count('<section data-component='), len(brief["slides"]))
        self.assertIn("fitDeck", html)
        self.assertIn("DeckMotion", html)
        self.assertIn("data-theme=\"executive-editorial\"", html)

    def test_three_page_modes_share_one_runtime(self) -> None:
        samples = registry.load_samples()
        brief = {
            "schema": "my-taste.deck-brief/1",
            "title": "Mixed modes",
            "slides": [
                {"component": "evidence.fact-grid",
                 "data": samples["evidence.fact-grid"], "mode": "standard"},
                {"component": "evidence.fact-grid",
                 "data": samples["evidence.fact-grid"], "mode": "composition",
                 "style": {"accent": "#c00"}},
                {"mode": "custom", "html": "<div class='hero'><h1>Custom</h1></div>",
                 "css": ".hero h1{font-size:72px}"},
            ],
        }
        self.assertEqual([], render_deck.validate_brief(brief))
        html = render_deck.render_deck(brief)
        self.assertIn('data-page-mode="standard"', html)
        self.assertIn('data-page-mode="composition"', html)
        self.assertIn('data-page-mode="custom"', html)
        self.assertIn("@scope", html)
        self.assertIn("deck-stage", html)
        self.assertIn("__deckLayout", html)
        creative = {"schema": "my-taste.creative-brief/1",
                    "slides": [{"html": "<p>host page</p>"}]}
        self.assertEqual([], render_deck.validate_brief(creative))
        self.assertIn("host page", render_deck.render_deck(creative))
        bad = {"schema": "my-taste.deck-brief/1", "slides": [{"mode": "custom"}]}
        self.assertTrue(any("custom" in item for item in render_deck.validate_brief(bad)))

    def test_saved_briefs_render_using_the_current_schema(self) -> None:
        deck = registry.sample_brief(registry.load_samples())
        for brief in (deck, {"schema": render_deck.CREATIVE_SCHEMA,
                             "slides": [{"html": "<p>host page</p>"}]}):
            with self.subTest(schema=brief["schema"]):
                previous = dict(brief, schema=brief["schema"].replace("my-taste.", "my-voice."))
                self.assertEqual(render_deck.render_deck(brief), render_deck.render_deck(previous))

    def test_renderer_probe_declares_all_page_modes(self) -> None:
        import subprocess
        done = subprocess.run(
            [sys.executable, str(HERE / "render_deck.py"), "--probe"],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(0, done.returncode, done.stderr)
        probe = json.loads(done.stdout)
        self.assertEqual("my-taste.renderer-probe/1", probe["schema"])
        self.assertEqual({"standard", "composition", "custom"}, set(probe["page_modes"]))
        self.assertTrue(probe["sha256"].startswith("sha256:"))

    def test_unknown_component_is_rejected(self) -> None:
        brief = {
            "schema": "my-taste.deck-brief/1",
            "slides": [{"component": "brand.does-not-exist", "data": {}}],
        }
        problems = render_deck.validate_brief(brief)
        self.assertTrue(any("不存在" in item for item in problems))

    def test_validate_has_no_problems(self) -> None:
        self.assertEqual(registry.validate(), [])

    def test_gallery_and_examples_exist(self) -> None:
        self.assertTrue((HERE / "gallery.html").exists())
        self.assertTrue((HERE / "examples" / "sample-deck.json").exists())
        self.assertTrue((HERE / "examples" / "sample-deck.html").exists())
        brief = json.loads((HERE / "examples" / "sample-deck.json").read_text(encoding="utf-8"))
        self.assertEqual(len(brief["slides"]), 5)

    def test_composition_variants_render(self) -> None:
        samples = registry.load_samples()
        facts = components.render("evidence.fact-grid", samples["evidence.fact-grid"], page=1, total=1)
        self.assertIn("is-lead", facts)
        flow = components.render("workflow.animated-flow", samples["workflow.animated-flow"], page=1, total=1)
        self.assertIn("is-focus", flow)
        bento = components.render("product.business-bento", samples["product.business-bento"], page=1, total=1)
        self.assertIn("is-hero", bento)

    def test_decision_matrix_accepts_cells_fallback(self) -> None:
        data = {
            "eyebrow": "决策",
            "title": "方案取舍",
            "options": ["A", "B"],
            "criteria": ["速度", "成本"],
            "cells": [["高", "低"], ["低", "高"]],
            "recommendation": "选 A",
        }
        html = components.render("strategy.decision-matrix", data, page=1, total=1)
        self.assertIn("c-rating", html)
        self.assertIn("选 A", html)


if __name__ == "__main__":
    unittest.main()

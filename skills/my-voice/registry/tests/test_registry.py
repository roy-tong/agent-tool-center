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
        self.assertEqual(index["schema"], "my-voice.presentation-registry/1")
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
        self.assertEqual(html.count('<section class="slide'), len(brief["slides"]))
        self.assertIn("fitDeck", html)
        self.assertIn("DeckMotion", html)
        self.assertIn("data-theme=\"executive-editorial\"", html)

    def test_unknown_component_is_rejected(self) -> None:
        brief = {
            "schema": "my-voice.deck-brief/1",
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

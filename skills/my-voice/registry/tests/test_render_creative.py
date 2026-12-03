from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGISTRY = HERE.parent
sys.path.insert(0, str(REGISTRY))

import render_creative  # noqa: E402


BRIEF = {
    "schema": "my-voice.creative-brief/1",
    "title": "Test Creative Deck",
    "theme": "dark",
    "css": ".hero{font-size:72px}",
    "slides": [
        {"html": "<div class='hero'><h1>Hello</h1><p>World</p></div>", "theme": "dark"},
        {"html": "<div><h2>Second</h2><p>Motion</p></div>", "theme": "light", "motion": "fade"},
    ],
}


class RenderCreativeTest(unittest.TestCase):
    def test_validate(self) -> None:
        self.assertEqual(render_creative.validate_brief(BRIEF), [])
        bad = {"schema": "x", "slides": []}
        self.assertTrue(render_creative.validate_brief(bad))

    def test_render_reuses_tokens_and_measurement(self) -> None:
        html = render_creative.render_creative(BRIEF)
        self.assertIn('data-theme="dark"', html)
        self.assertIn("deck-stage", html)
        self.assertIn("Hello", html)
        self.assertIn("Second", html)
        self.assertIn("__deckLayout", html)
        self.assertIn("DeckMotion", html)
        self.assertIn("--font-sans", html)
        self.assertNotIn("<script src=", html)

    def test_render_rejects_empty_html(self) -> None:
        bad = dict(BRIEF)
        bad["slides"] = [{"html": ""}]
        with self.assertRaises(ValueError):
            render_creative.render_creative(bad)


if __name__ == "__main__":
    unittest.main()

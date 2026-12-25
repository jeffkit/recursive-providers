#!/usr/bin/env python3
"""Unit tests for scripts/sync_providers.py (no network).

Run from the repo root:
    python3 -m unittest scripts/test_sync_providers.py -v
"""

import sys
import unittest
from pathlib import Path

# The module under test lives beside this file, not in a package.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sync_providers import pick_default_model  # noqa: E402


def _model(name: str, context_window: int, priced: bool) -> dict:
    pricing = {"input_per_million": 1.0, "output_per_million": 2.0} if priced else None
    return {"name": name, "context_window": context_window, "pricing": pricing}


class PickDefaultModelTest(unittest.TestCase):
    def test_preferred_model_wins(self):
        meta = {"preferred": ["groq/llama-3.3-70b-versatile"]}
        models = [_model("llama-3.3-70b-versatile", 128_000, True),
                  _model("gigantic", 10_000_000, True)]
        self.assertEqual(pick_default_model(meta, models), "llama-3.3-70b-versatile")

    def test_unpriced_preferred_model_is_skipped(self):
        # A preferred model that LiteLLM lists without pricing must not
        # become the default (validation would reject the catalog).
        meta = {"preferred": ["groq/free-preview"]}
        models = [_model("free-preview", 128_000, False),
                  _model("paid", 32_000, True)]
        self.assertEqual(pick_default_model(meta, models), "paid")

    def test_fallback_is_the_largest_priced_model(self):
        # jeffkit/recursive-providers#7: the preferred models were delisted
        # and the largest-context model carried no pricing.
        meta = {"preferred": ["groq/llama-3.3-70b-versatile"]}
        models = [_model("minimaxai/minimax-m2.7", 1_000_000, False),
                  _model("qwen/qwen3.8-27b", 256_000, True),
                  _model("small", 8_000, True)]
        self.assertEqual(pick_default_model(meta, models), "qwen/qwen3.8-27b")

    def test_no_priced_model_yields_empty_default(self):
        meta = {"preferred": []}
        models = [_model("free-only", 128_000, False)]
        self.assertEqual(pick_default_model(meta, models), "")

    def test_no_models_at_all(self):
        self.assertEqual(pick_default_model({"preferred": []}, []), "")

    def test_manual_provider_keeps_its_authored_default(self):
        meta = {"manual": True, "default_model": "authored"}
        models = [_model("authored", 4_096, False), _model("other", 8_192, True)]
        self.assertEqual(pick_default_model(meta, models), "authored")


if __name__ == "__main__":
    unittest.main()

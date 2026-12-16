"""Tests for the third-party LLM/API processor registry."""

import unittest

from pp33_mapper.registry import PROVIDER_REGISTRY, get_provider, list_providers


class TestRegistry(unittest.TestCase):
    def test_registry_has_expected_providers(self) -> None:
        ids = {p.id for p in PROVIDER_REGISTRY}
        for expected in ("openai", "anthropic", "google_gemini", "deepseek", "ollama_local"):
            self.assertIn(expected, ids)

    def test_get_provider_returns_profile_or_none(self) -> None:
        openai = get_provider("openai")
        self.assertIsNotNone(openai)
        assert openai is not None
        self.assertTrue(openai.is_cross_border)
        self.assertEqual(openai.primary_jurisdiction, "US")

        ollama = get_provider("ollama_local")
        self.assertIsNotNone(ollama)
        assert ollama is not None
        self.assertFalse(ollama.is_cross_border)
        self.assertEqual(ollama.primary_jurisdiction, "ID")

        self.assertIsNone(get_provider("nonexistent_provider"))

    def test_list_providers_returns_copy(self) -> None:
        items = list_providers()
        self.assertEqual(len(items), len(PROVIDER_REGISTRY))
        self.assertIn("domains", items[0].to_dict())


if __name__ == "__main__":
    unittest.main()

import unittest

from backend.main import build_prompt_for_language, resolve_engine


class BackendFeatureTests(unittest.TestCase):
    def test_language_prompt_for_hinglish(self):
        prompt = build_prompt_for_language("hinglish")
        self.assertIn("Hinglish", prompt)
        self.assertIn("legal", prompt.lower())

    def test_engine_resolution_prefers_openai_when_api_key_exists(self):
        self.assertEqual(resolve_engine("auto", "sk-test-key"), "openai")
        self.assertEqual(resolve_engine("auto", ""), "tfidf")


if __name__ == "__main__":
    unittest.main()

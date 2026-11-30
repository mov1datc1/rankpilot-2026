import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


AI_ENGINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AI_ENGINE))

from utils.model_factory import get_model_profile, get_model_settings  # noqa: E402


class RaisingJudge:
    def with_structured_output(self, *args, **kwargs):
        raise RuntimeError("judge unavailable")


class ReleaseGateTests(unittest.TestCase):
    def test_judge_profile_preserves_independent_model_with_bounded_reasoning(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = get_model_settings("judge")
            profile = get_model_profile("judge")
        self.assertEqual("gpt-5.6-sol", settings["model"])
        self.assertEqual("medium", settings["reasoning_effort"])
        self.assertEqual(8192, settings["max_tokens"])
        self.assertEqual(0, settings["max_retries"])
        self.assertTrue(settings["use_responses_api"])
        self.assertEqual("responses", profile["api_mode"])









if __name__ == "__main__":
    unittest.main()

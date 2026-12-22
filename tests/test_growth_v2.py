from test_baseline import *
from episode_schema import adapt_legacy, validate, digest

class Schema(unittest.TestCase):
    def test_adapter(self):
        legacy = {"beats": [{"text":"Narration", "visual_type":"ILLUSTRATION", "image":"assets/one.png"}]}
        a = adapt_legacy(legacy, "Physics", "short", 45)
        self.assertEqual(a["legacy_digest"], digest(legacy))
        self.assertNotIn("id", legacy["beats"][0])
        with self.assertRaises(ValueError):
            validate({**a, "format":"unknown"})
        with self.assertRaises(ValueError):
            validate({**a, "target_seconds":float("nan")})

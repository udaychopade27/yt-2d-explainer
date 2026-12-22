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

class Evidence(unittest.TestCase):
    def test_unknown_is_draft(self):
        from research_dossier_generator import generate_dossier_for_topic
        dossier, claims, matrix = generate_dossier_for_topic("unrecognized topic 123")
        self.assertEqual(dossier["research_status"], "draft_unverified")
        self.assertEqual(claims["claims"], [])
        self.assertEqual(matrix["decisions"], [])
    def test_empty_fails(self):
        from evidence import review_evidence
        self.assertTrue(review_evidence({"topic":"X","beats":[]}, {"topic":"X","claims":[]}))

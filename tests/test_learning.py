import unittest
from goldenbrick import learning, materials


class LearningTests(unittest.TestCase):
    def test_every_material_category_has_study_sources(self):
        cats = {r["category"] for r in materials.records().values()}
        self.assertEqual(cats - set(learning.BY_CATEGORY), set())

    def test_links_are_https_and_disclaimer_present(self):
        out = learning.study_sources(["Concrete", "Steel"])
        for xs in [*out["by_category"].values(), out["always"]]:
            for s in xs:
                self.assertTrue(s["url"].startswith("https://"))
        self.assertIn("not read", out["disclaimer"])

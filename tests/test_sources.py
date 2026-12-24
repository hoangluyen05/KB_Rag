import unittest
from sources import load_manifest

class SourcesTest(unittest.TestCase):
    def test_required_sources_and_unique_urls(self):
        sources = load_manifest()
        ids = {s["id"] for s in sources}
        self.assertEqual(len(ids), len(sources))
        self.assertTrue({"WHO_DIABETES", "NIDDK_TESTS", "NIDDK_SYMPTOMS", "CDC_RISK",
                         "NHS_DIABETES", "HEART_WHO", "HEART_CDC", "HEART_NHS",
                         "HEART_NHLBI", "HEART_DATA", "DIABETES_PRACTICE_DATASET"} <= ids)
        self.assertEqual(len(sources), len({s["url"] for s in sources}))

if __name__ == "__main__": unittest.main()

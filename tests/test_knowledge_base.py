import unittest
from knowledge_base.build_kb import build

class KBTest(unittest.TestCase):
    def test_builds_knowledge_chunks(self):
        self.assertGreaterEqual(build(), 5)

if __name__ == "__main__": unittest.main()

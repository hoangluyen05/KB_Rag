import unittest
from rag.retrieval import retrieve

class RetrievalTest(unittest.TestCase):
    def test_retrieval_returns_source_trace(self):
        result = retrieve("triệu chứng khát tiểu", 3)
        self.assertTrue(result)
        self.assertTrue(all(c["source_id"] and c["id"] for c in result))

if __name__ == "__main__": unittest.main()

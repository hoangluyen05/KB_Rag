import unittest
from agents.orchestrator import MultiAgentOrchestrator

class OfflineGraph:
    def search_chunks(self, question, limit=5, **kwargs): return []
    def lookup(self, question, **kwargs): return []

class MultiAgentTest(unittest.TestCase):
    def test_agent_pipeline_returns_grounded_sources_offline(self):
        orchestrator = MultiAgentOrchestrator(OfflineGraph(), "http://127.0.0.1:1", "not-installed")
        result = orchestrator.run("Biểu hiện bệnh tiểu đường là gì?")
        self.assertEqual(5, len(result["agent_trace"]))
        self.assertTrue(result["sources"])
        self.assertEqual("local_kb", result["retrieval_backend"])

if __name__ == "__main__": unittest.main()

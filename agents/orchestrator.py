import time
from agents.heart_prediction_agent import HeartPredictionAgent
from rag.retrieval import retrieve
from agents.safety_agent import SafetyAgent
from agents.query_agent import QueryAgent
from agents.retrieval_agent import RetrievalAgent
from agents.graph_agent import GraphAgent
from agents.response_agent import ResponseAgent
from agents.prediction_agent import PredictionAgent

class MultiAgentOrchestrator:
    """Runs the specialists in order and returns a transparent trace."""
    def __init__(self, graph_store, base_url, model):
        self.safety = SafetyAgent()
        self.router = QueryAgent()
        self.retriever = RetrievalAgent(graph_store)
        self.graph = GraphAgent(graph_store)
        self.responder = ResponseAgent()
        self.predictor = PredictionAgent()
        self.heart = HeartPredictionAgent()
        self.base_url, self.model = base_url, model

    def run(self, question, disease=None):
        safety = self._timed(self.safety.run, question)
        if safety["emergency_signals"]:
            return dict(answer="Hãy gọi cấp cứu địa phương ngay. Nhờ người bên cạnh hỗ trợ, không tự lái xe và không chờ kết quả dự đoán hoặc trả lời của chatbot.",
                        urgent=True, sources=[], llm_used=False, agent_trace=[safety],
                        chunk_count=0, retrieval_backend="safety")
        routing = self._timed(self.router.run, question, disease)
        disease = routing["disease"]
        retrieval = self._timed(self.retriever.run, question, routing["topics"], disease)
        graph = self._timed(self.graph.run, question, disease)
        urls = {c["source_url"] for c in retrieval["chunks"]}
        graph["facts"] = [f for f in graph["facts"] if f.get("source_url") in urls]
        response = self._timed(self.responder.run, question, retrieval["chunks"], graph["facts"], safety, self.base_url, self.model)
        trace = [safety, routing, {k:v for k,v in retrieval.items() if k != "chunks"}, graph, response]
        return {"disease": disease, "answer": response["answer"], "llm_used": response["llm_used"],
                "sources": self._sources(retrieval["chunks"]), "agent_trace": trace,
                "retrieval_backend": retrieval["backend"], "chunk_count": len(retrieval["chunks"])}

    def run_heart_prediction(self, payload):
        result = self._timed(self.heart.run, payload)
        try:
            chunks = retrieve("điện tâm đồ gắng sức", 1, "heart", ["tests_diagnosis"])
            chunks += retrieve("yếu tố nguy cơ bệnh tim", 1, "heart", ["risk_factors"])
            result["sources"] = self._sources(chunks)
            result["context"] = [c["content"] for c in chunks]
        except (OSError, ValueError, KeyError):
            result["context"] = []
        return result

    def run_prediction(self, payload):
        return self._timed(self.predictor.run, payload)

    @staticmethod
    def _timed(fn, *args):
        start = time.perf_counter()
        result = fn(*args)
        result["elapsed_ms"] = round((time.perf_counter() - start) * 1000, 1)
        return result

    @staticmethod
    def _sources(chunks):
        seen, sources = set(), []
        for chunk in chunks:
            url = chunk.get("source_url", "")
            if url and url not in seen:
                seen.add(url)
                sources.append({"title": chunk.get("source_title") or chunk.get("title"),
                                "url": url, "organization": chunk.get("source_name", "")})
        return sources

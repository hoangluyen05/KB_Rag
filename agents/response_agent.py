from rag.generation import generate

class ResponseAgent:
    def run(self, question, chunks, graph_facts, safety, base_url, model):
        answer, llm_used = generate(question, chunks, base_url, model, graph_facts=graph_facts, safety=safety)
        return {"agent": "ResponseAgent", "status": "generated_with_llm" if llm_used else "grounded_kb_fallback",
                "answer": answer, "llm_used": llm_used}

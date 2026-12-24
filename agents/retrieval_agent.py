from rag.retrieval import retrieve, dataset_query


class RetrievalAgent:
    def __init__(self, graph_store):
        self.graph_store = graph_store

    def run(self, question, topics, disease="diabetes"):
        domains = ["heart", "diabetes"] if disease == "both" else [disease]
        chunks, backends = [], set()
        for domain in domains:
            query = question
            if disease == "both":
                query += " nguy cơ bệnh tim" if domain == "heart" else " biến chứng tim"
            limit = 1 if disease == "both" else 2
            selected = []
            if not dataset_query(query):
                selected = self.graph_store.search_chunks(query, limit=limit, disease=domain, topics=topics)
            if selected:
                backends.add("neo4j")
            else:
                selected = retrieve(query, limit, domain, topics)
                backends.add("local_kb")
            chunks.extend(selected)
        return {"agent": "RetrievalAgent", "status": "retrieved" if chunks else "empty",
                "chunks": chunks, "backend": "+".join(sorted(backends))}
class GraphAgent:
    def __init__(self, graph_store):
        self.graph_store = graph_store

    def run(self, question, disease="diabetes"):
        result = self.graph_store.lookup(question, disease=disease)
        return {"agent": "GraphAgent", "status": "enriched" if result else "unavailable_or_no_match", "facts": result}

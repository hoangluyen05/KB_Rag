import threading
import time

class Neo4jStore:
    def __init__(self, uri, user, password):
        self.uri, self.user, self.password = uri, user, password
        self._driver_instance = None
        self._lock = threading.Lock()
        self._failed_until = 0.0
        self._status_cache = None
        self._status_cache_until = 0.0

    def _cooling_down(self):
        return time.monotonic() < self._failed_until

    def _mark_failure(self, exc):
        with self._lock:
            self._failed_until = time.monotonic() + 30
            self._status_cache = {"connected": False, "uri": self.uri, "detail": str(exc)[:160]}
            self._status_cache_until = self._failed_until

    def _driver(self):
        if not self.password: raise RuntimeError("Neo4j password is not configured")
        if self._cooling_down(): raise RuntimeError("Neo4j connection is cooling down after a recent failure")
        # Keep Neo4j optional for local KB/RAG usage. The graph connector is
        # only imported when a graph operation is actually requested.
        from neo4j import GraphDatabase
        if self._driver_instance is None:
            with self._lock:
                if self._driver_instance is None:
                    self._driver_instance = GraphDatabase.driver(
                        self.uri, auth=(self.user, self.password),
                        connection_timeout=1.5, connection_acquisition_timeout=1.5,
                        max_connection_pool_size=10)
        return self._driver_instance

    def status(self):
        if self._status_cache and time.monotonic() < self._status_cache_until:
            return dict(self._status_cache)
        try:
            self._driver().verify_connectivity()
            self._status_cache = {"connected": True, "uri": self.uri}
            self._status_cache_until = time.monotonic() + 5
            return dict(self._status_cache)
        except Exception as exc:
            self._mark_failure(exc)
            return dict(self._status_cache)

    def seed(self, cypher_path):
        statements = [s.strip().removesuffix(";") for s in cypher_path.read_text(encoding="utf-8").splitlines() if s.strip()]
        with self._driver().session() as session:
            for statement in statements: session.run(statement).consume()
    def counts(self):
        with self._driver().session() as session:
            record = session.run("MATCH (n) RETURN count(n) AS nodes").single()
            rels = session.run("MATCH ()-[r]->() RETURN count(r) AS relationships").single()
            return {"nodes": record["nodes"], "relationships": rels["relationships"]}
    def graph_preview(self):
        try:
            if self._cooling_down(): return {"available": False, "edges": [], "detail": "Neo4j unavailable; using local KB"}
            with self._driver().session() as session:
                rows = session.run("MATCH (a)-[r]->(b) RETURN coalesce(a.id,a.name) AS source, labels(a) AS source_labels, type(r) AS relation, coalesce(b.id,b.name) AS target, labels(b) AS target_labels, r.source_url AS source_url LIMIT 150")
                return {"available": True, "edges": [dict(row) for row in rows]}
        except Exception as exc:
            self._mark_failure(exc)
            return {"available": False, "edges": [], "detail": str(exc)[:160]}

    def search_chunks(self, question, limit=5, disease="diabetes", topics=()):
        from rag.retrieval import terms_for
        terms = terms_for(question)
        if not terms or self._cooling_down():
            return []
        try:
            with self._driver().session() as session:
                rows = session.run("""
                    MATCH (c:KnowledgeChunk)-[:REFERENCES]->(s:Source)
                    WHERE coalesce(c.disease,'diabetes') = $disease
                    AND NOT (coalesce(c.content_type,'') STARTS WITH 'dataset')
                    WITH c,s, reduce(n=0, term IN $terms | n +
                        CASE WHEN toLower(c.title+' '+c.content) CONTAINS term THEN 1 ELSE 0 END)
                        + CASE WHEN c.category IN $topics THEN 5 ELSE 0 END AS score
                    WHERE score > 0
                    RETURN c.id AS id,c.title AS title,c.content AS content,c.disease AS disease,
                        c.category AS category,c.source_id AS source_id,s.name AS source_name,
                        s.title AS source_title,s.url AS source_url,score
                    ORDER BY score DESC LIMIT $limit
                """, terms=terms, limit=limit, disease=disease, topics=list(topics))
                hits = [dict(row) for row in rows]
                return [h for h in hits if h["score"] >= hits[0]["score"] - 1]
        except Exception as exc:
            self._mark_failure(exc)
            return []

    def lookup(self, question, disease="diabetes"):
        from rag.retrieval import terms_for, dataset_query
        terms = terms_for(question)
        if not terms or self._cooling_down() or dataset_query(question):
            return []
        try:
            with self._driver().session() as session:
                rows = session.run("""
                    MATCH (a:MedicalEntity)-[r]->(b:MedicalEntity)
                    WHERE ($disease='both' OR coalesce(r.disease,'diabetes')=$disease)
                    AND any(term IN $terms WHERE toLower(a.name) CONTAINS term OR toLower(b.name) CONTAINS term)
                    RETURN a.name AS entity, type(r) AS relation, b.name AS related,
                        r.source_url AS source_url LIMIT 12
                """, terms=terms, disease=disease)
                return [dict(row) for row in rows]
        except Exception as exc:
            self._mark_failure(exc)
            return []

QUERIES = {
  "counts": "MATCH (n) RETURN labels(n) AS labels, count(*) AS count ORDER BY labels",
  "symptoms": "MATCH (c:KnowledgeChunk)-[:ABOUT]->(t:Topic {id:'symptoms'}) RETURN c.title AS title, c.content AS content, c.source_url AS source",
  "source_for_chunk": "MATCH (c:KnowledgeChunk {id:$id})-[:REFERENCES]->(s:Source) RETURN c, s"
}

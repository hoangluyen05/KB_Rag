"""Import the generated KB/Knowledge Graph into a running Neo4j database."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import Config
from graph.neo4j_connection import Neo4jStore
from knowledge_base.build_kb import build

if __name__ == "__main__":
    build()
    store = Neo4jStore(Config.NEO4J_URI, Config.NEO4J_USER, Config.NEO4J_PASSWORD)
    status = store.status()
    if not status["connected"]:
        raise SystemExit(f"Neo4j is unavailable at {Config.NEO4J_URI}: {status.get('detail')}")
    cypher = Path(__file__).with_name("kb.cypher")
    store.seed(cypher)
    print(f"Imported {cypher} into Neo4j; counts: {store.counts()}")

import json
import re
from functools import lru_cache
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sources import load_manifest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "knowledge_base" / "curated_chunks.json"
DATASET_DATA = ROOT / "knowledge_base" / "dataset_chunks.json"
@lru_cache(maxsize=1)
def _load_chunks():
    chunks = json.loads(DATA.read_text(encoding="utf-8"))
    if DATASET_DATA.exists():
        chunks.extend(json.loads(DATASET_DATA.read_text(encoding="utf-8")))
    sources = {s["id"]: s for s in load_manifest()}
    for chunk in chunks:
        chunk.setdefault("disease", "diabetes")
        source = sources.get(chunk.get("source_id"), {})
        chunk["source_name"] = source.get("organization", "Nguồn chưa xác định")
        chunk["source_url"] = source.get("url", "")
        chunk["source_title"] = source.get("title", "")
    return chunks


def dataset_query(query):
    return any(t in query.casefold() for t in (
        "dataset", "csv", "pima", "outcome", "bộ dữ liệu", "tập dữ liệu", "bản ghi",
        "fastingbs", "oldpeak", "st_slope", "maxhr", "restingecg", "exerciseangina", "heartdisease"))


def terms_for(query):
    stop = set("là gì có và tôi cho biết về như thế nào các hay của bệnh được không khi với thì này đến làm một những".split())
    return sorted({t for t in re.findall(r"\w+", query.casefold()) if len(t) >= 2 and t not in stop})


def retrieve(query, limit=5, disease="diabetes", topics=()):
    terms = terms_for(query)
    data = dataset_query(query)
    ranked = []
    for chunk in _load_chunks():
        if disease != "both" and chunk["disease"] != disease:
            continue
        if chunk.get("content_type", "summary").startswith("dataset") != data:
            continue
        text = (chunk["title"] + " " + chunk["content"]).casefold()
        score = sum(t in text for t in terms)
        if not score and query and chunk["category"] not in topics:
            continue
        score += 5 * (chunk["category"] in topics)
        score += 8 * any(t in text for t in terms if t in ("fastingbs", "oldpeak", "st_slope", "maxhr", "exerciseangina", "restingecg"))
        ranked.append((score, chunk))
    ranked.sort(key=lambda pair: -pair[0])
    return [chunk for score, chunk in ranked[:limit] if not query or score >= ranked[0][0] - 1]

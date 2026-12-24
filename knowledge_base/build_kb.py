import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sources import load_manifest

ROOT = Path(__file__).resolve().parent

# Medical entities and edges are intentionally limited to claims supported by
# the reviewed source pages. Relationship properties preserve provenance.
ENTITIES = [
    ("diabetes", "Bệnh tiểu đường", "Disease"), ("type1", "Tiểu đường type 1", "Disease"),
    ("type2", "Tiểu đường type 2", "Disease"), ("gestational", "Tiểu đường thai kỳ", "Disease"),
    ("thirst", "Khát nhiều", "Symptom"), ("urination", "Tiểu nhiều", "Symptom"),
    ("blurred_vision", "Nhìn mờ", "Symptom"), ("fatigue", "Mệt mỏi", "Symptom"),
    ("weight_loss", "Sụt cân không chủ ý", "Symptom"), ("overweight", "Thừa cân hoặc béo phì", "RiskFactor"),
    ("family_history", "Tiền sử gia đình", "RiskFactor"), ("age", "Tuổi cao hơn", "RiskFactor"),
    ("low_activity", "Ít hoạt động thể chất", "RiskFactor"), ("prediabetes", "Tiền tiểu đường", "RiskFactor"),
    ("gestational_history", "Tiền sử tiểu đường thai kỳ", "RiskFactor"),
    ("blood_test", "Xét nghiệm máu", "MedicalTest"), ("fpg", "Glucose huyết tương lúc đói", "MedicalTest"),
    ("a1c", "Xét nghiệm HbA1c", "MedicalTest"), ("ogtt", "Nghiệm pháp dung nạp glucose", "MedicalTest"),
    ("heart", "Bệnh tim mạch và đột quỵ", "Complication"), ("kidney", "Bệnh thận", "Complication"),
    ("nerve", "Tổn thương thần kinh", "Complication"), ("eyes", "Vấn đề thị lực", "Complication"),
    ("dka", "Nhiễm toan ceton do đái tháo đường", "Complication"),
    ("healthy_diet", "Chế độ ăn lành mạnh", "Prevention"), ("exercise", "Hoạt động thể chất", "Prevention"),
    ("healthy_weight", "Duy trì cân nặng phù hợp", "Prevention"), ("no_tobacco", "Tránh thuốc lá", "Prevention"),
]
EDGES = [
    ("diabetes", "HAS_TYPE", "type1", "WHO_DIABETES"), ("diabetes", "HAS_TYPE", "type2", "WHO_DIABETES"),
    ("diabetes", "HAS_TYPE", "gestational", "NHS_DIABETES"),
    *[("diabetes", "HAS_SYMPTOM", sid, "WHO_DIABETES") for sid in ("thirst", "urination", "blurred_vision", "fatigue", "weight_loss")],
    *[("type2", "HAS_RISK_FACTOR", rid, "NIDDK_SYMPTOMS") for rid in ("overweight", "family_history", "age", "low_activity", "prediabetes", "gestational_history")],
    *[("diabetes", "ASSESSED_BY", tid, "NIDDK_TESTS") for tid in ("blood_test", "fpg", "a1c", "ogtt")],
    *[("diabetes", "MAY_CAUSE_COMPLICATION", cid, "NHS_DIABETES") for cid in ("heart", "kidney", "nerve", "eyes")],
    ("type1", "MAY_HAVE_URGENT_COMPLICATION", "dka", "NIDDK_SYMPTOMS"),
    ("type2", "MAY_HAVE_URGENT_COMPLICATION", "dka", "NIDDK_SYMPTOMS"),
    *[("type2", "RISK_REDUCED_BY", pid, "CDC_RISK") for pid in ("healthy_diet", "exercise", "healthy_weight")],
    ("type2", "RISK_REDUCED_BY", "no_tobacco", "WHO_DIABETES"),
]

ENTITIES.extend([
    ("heart_disease", "Bệnh tim", "Disease"), ("heart_cad", "Bệnh mạch vành", "Disease"),
    ("heart_bp", "Tăng huyết áp", "RiskFactor"), ("heart_ecg", "Điện tâm đồ", "MedicalTest"),
    ("heart_attack", "Nhồi máu cơ tim", "Disease"), ("heart_pain", "Đau ngực", "Symptom"),
])
EDGES.extend([
    ("heart_disease", "HAS_TYPE", "heart_cad", "HEART_CDC"),
    ("heart_disease", "HAS_RISK_FACTOR", "heart_bp", "HEART_CDC"),
    ("heart_disease", "HAS_RISK_FACTOR", "diabetes", "HEART_CDC"),
    ("heart_cad", "ASSESSED_BY", "heart_ecg", "HEART_NHLBI"),
    ("heart_attack", "HAS_SYMPTOM", "heart_pain", "HEART_NHS"),
    ("heart_disease", "RISK_REDUCED_BY", "no_tobacco", "HEART_WHO"),
])


def q(value):
    return json.dumps(value, ensure_ascii=False)

def build():
    sources = {s["id"]: s for s in load_manifest()}
    chunks = json.loads((ROOT / "curated_chunks.json").read_text(encoding="utf-8"))
    dataset_path = ROOT / "dataset_chunks.json"
    if dataset_path.exists():
        chunks.extend(json.loads(dataset_path.read_text(encoding="utf-8")))
    lines = ["CREATE CONSTRAINT source_id IF NOT EXISTS FOR (n:Source) REQUIRE n.id IS UNIQUE;",
             "CREATE CONSTRAINT chunk_id IF NOT EXISTS FOR (n:KnowledgeChunk) REQUIRE n.id IS UNIQUE;",
             "CREATE CONSTRAINT topic_id IF NOT EXISTS FOR (n:Topic) REQUIRE n.id IS UNIQUE;",
             "CREATE CONSTRAINT document_id IF NOT EXISTS FOR (n:Document) REQUIRE n.id IS UNIQUE;",
             "CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (n:MedicalEntity) REQUIRE n.id IS UNIQUE;"]
    for source in sources.values():
        sid = q(source['id'])
        lines.append(f"MERGE (s:Source {{id: {sid}}}) SET s.disease = {q(source['disease'])}, s.name = {q(source['organization'])}, s.title = {q(source['title'])}, s.url = {q(source['url'])}, s.accessed_at = {q(source['accessed_at'])} MERGE (d:Document {{id: {sid}}}) SET d.title = {q(source['title'])}, d.url = {q(source['url'])}, d.accessed_at = {q(source['accessed_at'])} MERGE (d)-[:PUBLISHED_BY]->(s);")
    for chunk in chunks:
        source = sources[chunk["source_id"]]
        lines.append(f"MERGE (c:KnowledgeChunk {{id: {q(chunk['id'])}}}) SET c.disease = {q(source['disease'])}, c.section = {q(chunk.get('section',''))}, c.title = {q(chunk['title'])}, c.content = {q(chunk['content'])}, c.category = {q(chunk['category'])}, c.source_id = {q(source['id'])}, c.source_url = {q(source['url'])}, c.source_name = {q(source['organization'])}, c.language = 'vi', c.content_type = {q(chunk.get('content_type', 'summary'))} WITH c MERGE (s:Source {{id: {q(source['id'])}}}) MERGE (d:Document {{id: {q(source['id'])}}}) MERGE (c)-[:REFERENCES]->(s) MERGE (c)-[:PART_OF]->(d);")
        lines.append(f"MERGE (t:Topic {{id: {q(('heart_' if source['disease']=='heart' else '') + chunk['category'])}}}) SET t.name = {q(chunk['category'])} WITH t MATCH (c:KnowledgeChunk {{id: {q(chunk['id'])}}}) MERGE (c)-[:ABOUT]->(t);")
    for entity_id, name, label in ENTITIES:
        lines.append(f"MERGE (e:MedicalEntity:{label} {{id: {q(entity_id)}}}) SET e.name = {q(name)}, e.kind = {q(label)};")
    for left, relation, right, source_id in EDGES:
        source = sources[source_id]
        lines.append(f"MATCH (a:MedicalEntity {{id: {q(left)}}}), (b:MedicalEntity {{id: {q(right)}}}) MERGE (a)-[r:{relation}]->(b) SET r.disease = {q(source['disease'])}, r.source_id = {q(source_id)}, r.source_url = {q(source['url'])};")
    (ROOT / "kb.cypher").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(chunks)

if __name__ == "__main__": print(f"Generated kb.cypher with {build()} curated knowledge chunks")

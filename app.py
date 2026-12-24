import json
from flask import Flask, jsonify, render_template, request
from config import Config
from graph.neo4j_connection import Neo4jStore
from agents import MultiAgentOrchestrator
from screening.risk_assessment import assess_modasian, screening_notice
from sources import load_manifest
from agents.heart_prediction_agent import InvalidFields, dataset, BOUNDS
from rag.retrieval import _load_chunks

app = Flask(__name__)
app.config.from_object(Config)
store = Neo4jStore(Config.NEO4J_URI, Config.NEO4J_USER, Config.NEO4J_PASSWORD)
orchestrator = MultiAgentOrchestrator(store, Config.OLLAMA_BASE_URL, Config.OLLAMA_MODEL)

@app.get("/")
def home():
    return render_template("index.html", bounds=BOUNDS)

@app.get("/api/status")
def status():
    graph = store.status()
    sources = load_manifest()
    return jsonify({"sources": len(sources), "documents": len(sources),
        "chunks": len(_load_chunks()), "neo4j": graph,
        "llm": {"configured": bool(Config.OLLAMA_BASE_URL and Config.OLLAMA_MODEL), "provider": "Ollama", "model": Config.OLLAMA_MODEL},
        "heart_prediction": {"registered": True, "ready": orchestrator.heart.ready()},
        "rag": "ready", "agents": ["SafetyAgent", "QueryAgent", "RetrievalAgent", "GraphAgent", "ResponseAgent", "PredictionAgent", "HeartPredictionAgent"]})

@app.get("/api/sources")
def sources():
    return jsonify(load_manifest())

@app.get("/api/dataset")
def dataset_info():
    path = __import__("pathlib").Path(__file__).resolve().parent / "knowledge_base" / "dataset_chunks.json"
    if not path.exists():
        return jsonify({"available": False, "message": "Chưa chạy knowledge_base/import_dataset.py."}), 404
    chunks = json.loads(path.read_text(encoding="utf-8"))
    profile = chunks[0]
    return jsonify({
        "available": True, "title": profile["title"], "row_count": profile["row_count"],
        "columns": profile["columns"], "outcome_counts": profile["outcome_counts"],
        "zero_counts": profile["zero_counts"],
        "message": "Dataset tham khảo; không đại diện cho dân số Việt Nam và không dùng để tự chẩn đoán.",
    })

@app.post("/api/predict")
def predict():
    try:
        return jsonify(orchestrator.run_prediction(request.get_json(silent=True) or {}))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 503
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 503

@app.get("/api/dataset/heart")
def heart_dataset():
    try:
        return jsonify(dataset()[2])
    except (OSError, ValueError):
        return jsonify(error="Không đọc được heart.csv."), 503


@app.post("/api/predict/heart")
def heart_predict():
    try:
        return jsonify(orchestrator.run_heart_prediction(request.get_json(silent=True)))
    except InvalidFields as exc:
        return jsonify(error=str(exc), errors=exc.errors), 400
    except (RuntimeError, ImportError):
        return jsonify(error="Mô hình tim chưa sẵn sàng. Hãy kiểm tra thư viện và chạy scripts/train_heart_model.py."), 503


@app.get("/api/graph")
def graph():
    return jsonify(store.graph_preview())

@app.post("/api/chat")
def chat():
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or not isinstance(body.get("question"), str):
        return jsonify(error="Nhập câu hỏi trước."), 400
    question = body["question"].strip()
    if not question:
        return jsonify({"error": "Nhập câu hỏi trước."}), 400
    disease = body.get("disease")
    if disease not in (None, "diabetes", "heart", "both"):
        return jsonify(error="Chủ đề không hợp lệ."), 400
    result = orchestrator.run(question, disease)
    if not result.get("urgent") and result["chunk_count"] == 0:
        return jsonify({"answer": "Tôi chưa tìm thấy nội dung phù hợp trong KB. Hãy hỏi lại cụ thể hơn hoặc tham khảo nhân viên y tế.", "sources": []})
    return jsonify(result)

@app.get("/api/screening")
def screening():
    return jsonify(screening_notice())

@app.post("/api/screening/assess")
def assess_screening():
    payload = request.get_json(silent=True) or {}
    try:
        return jsonify(assess_modasian(payload))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)

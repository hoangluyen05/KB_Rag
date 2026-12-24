import requests
import os
import threading
import time
from rag.context_builder import build_context

SYSTEM = "Bạn là trợ lý giáo dục sức khỏe bằng tiếng Việt. Chỉ trả lời dựa trên ngữ cảnh được cung cấp; nếu thiếu thông tin hãy nói rõ. Không chẩn đoán, không kê đơn và khuyến khích trao đổi nhân viên y tế. Chỉ dùng nguồn trong ngữ cảnh. Không tự đặt URL hoặc cho rằng nguồn y khoa xác nhận mô hình. Không ước tính hay diễn giải điểm mô hình thành nguy cơ cá nhân."
OLLAMA_TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "20"))
OLLAMA_CONNECT_TIMEOUT = float(os.getenv("OLLAMA_CONNECT_TIMEOUT_SECONDS", "0.7"))
_failure_lock = threading.Lock()
_ollama_failed_until = 0.0

def _fallback(chunks, safety):
    urgent = "Nếu đang khó thở, nôn ói, lơ mơ hoặc ngất, hãy tìm trợ giúp y tế khẩn cấp ngay.\n\n" if (safety or {}).get("emergency_signals") else ""
    return urgent + "Tóm tắt từ KB:\n" + "\n\n".join(f"• {c['content']} ([{c['source_name']}]({c['source_url']}))" for c in chunks)

def generate(question, chunks, base_url, model, graph_facts=None, safety=None):
    global _ollama_failed_until
    if not chunks:
        return "Chưa có tài liệu phù hợp.", False
    context = build_context(chunks)
    facts = "\n".join(f"- {x.get('entity')} — {x.get('relation')} — {x.get('related')} (nguồn: {x.get('source_url','')})" for x in (graph_facts or []))
    prompt = f"Ngữ cảnh KB:\n{context}\n\nDữ kiện Knowledge Graph:\n{facts or 'Không có dữ kiện graph phù hợp.'}\n\nLưu ý an toàn: {(safety or {}).get('instruction','Không chẩn đoán.')}\n\nCâu hỏi: {question}"
    if time.monotonic() < _ollama_failed_until:
        return _fallback(chunks, safety), False
    try:
        response = requests.post(f"{base_url}/api/chat", json={"model": model, "stream": False, "messages": [{"role":"system","content":SYSTEM},{"role":"user","content":prompt}]}, timeout=(OLLAMA_CONNECT_TIMEOUT, OLLAMA_TIMEOUT))
        response.raise_for_status()
        answer = response.json()["message"]["content"]
        _ollama_failed_until = 0.0
        return answer, True
    except Exception:
        with _failure_lock:
            _ollama_failed_until = time.monotonic() + 30
        return _fallback(chunks, safety), False

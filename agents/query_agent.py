class QueryAgent:
    """Routes the question to relevant knowledge topics without an LLM call."""
    TOPIC_TERMS = {
        "symptoms": ("triệu chứng", "biểu hiện", "khát", "tiểu nhiều", "mệt", "nhìn mờ"),
        "risk_factors": ("nguy cơ", "yếu tố", "di truyền", "gia đình", "béo phì", "thừa cân"),
        "tests_diagnosis": ("xét nghiệm", "chẩn đoán", "hba1c", "glucose", "đường huyết", "đo"),
        "prevention": ("phòng ngừa", "phòng tránh", "giảm nguy cơ", "ăn uống", "vận động"),
        "complications": ("biến chứng", "thận", "tim", "mắt", "thần kinh"),
        "urgent_signs": ("khó thở", "ngất", "lơ mơ", "nôn ói", "nôn mửa", "bất tỉnh", "hơi thở mùi"),
        "types": ("type 1", "type 2", "thai kỳ", "các loại", "phân loại"),
    }

    def run(self, question, disease=None):
        q = question.casefold()
        topics = [topic for topic, terms in self.TOPIC_TERMS.items() if any(term in q for term in terms)]
        heart = any(t in q for t in ("tim", "điện tâm đồ", "mạch vành", "ecg", "gắng sức", "cholesterol", "đau ngực", "heart", "fastingbs", "oldpeak", "maxhr", "st_slope", "exerciseangina"))
        diabetes = any(t in q for t in ("tiểu đường", "đái tháo", "hba1c", "pima", "diabetes"))
        if heart or diabetes:
            disease = "both" if heart and diabetes else "heart" if heart else "diabetes"
        if disease == "both":
            topics = ["complications", "risk_factors"]
        elif disease == "heart":
            topics = [t for t in topics if t != "complications"]
            if any(t in q for t in ("ecg", "điện tâm", "gắng sức", "điện tim")):
                topics = ["tests_diagnosis"]
            elif any(t in q for t in ("đau ngực", "nhồi máu", "dấu hiệu", "khó thở")):
                topics = ["symptoms"]
            elif "cholesterol" in q and not topics:
                topics = ["risk_factors"]
            elif "prevention" in topics:
                topics = ["prevention"]
            elif not topics and "là gì" in q and ("bệnh tim" in q or "mạch vành" in q):
                topics = ["overview"]
        return {"agent": "QueryAgent", "disease": disease or "diabetes", "status": "routed", "topics": topics or ["general"]}

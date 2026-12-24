import re
import unicodedata


class SafetyAgent:
    """Applies conservative health-safety rules before answer generation."""
    DIAGNOSIS_TERMS = ("tôi có bị", "tôi mắc", "chẩn đoán", "có bị tiểu đường", "kết luận bệnh")

    def run(self, question):
        q = question.casefold()
        normalized = "".join(c for c in unicodedata.normalize("NFD", q.replace("đ", "d"))
                             if not unicodedata.combining(c))
        signal = r"(?:dau (?:that |tuc |o |vung )?nguc|tuc nguc|nang nguc|that nguc|bop nghet nguc|de nang nguc|nguc (?:dau|bi de|bi bop|that|tuc|nhu bi bop|bi ep|bi that)|dau lan (?:ra|xuong) (?:tay|ham|co)|kho tho|khong tho duoc|ngat|lo mo|non oi|non mua|bat tinh)"
        emergency = False
        for clause in re.split(r"[,.;!]|\b(?:nhung|tuy nhien)\b", normalized):
            remaining = re.sub(r"\b(?:khong|chua|het) (?:he |bi |con |co |thay )?" + signal
                               + r"(?: (?:hay|va|hoac) " + signal + ")*", "", clause)
            if not re.search(r"\b" + signal + r"\b", remaining):
                continue
            current = re.search(r"\b(dang|bay gio|dot nhien|vua|hien tai|toi bi|toi thay|toi dau|toi kho)\b", remaining)
            general = re.search(r"\b(la gi|co phai|vi sao|tai sao|trieu chung|dau hieu|neu|da het|truoc day|nguyen nhan|co nghia)\b", remaining)
            hypothetical = re.search(r"\b(neu|gia su|truoc day|da het)\b", remaining)
            immediate = re.search(r"\b(bay gio|hien tai|dot nhien|dang bi|dang dau|dang kho tho)\b", remaining)
            emergency |= bool(immediate or (not hypothetical and (current or not general)))
        asks_diagnosis = any(term in q for term in self.DIAGNOSIS_TERMS)
        return {
            "agent": "SafetyAgent",
            "status": "urgent" if emergency else "checked",
            "emergency_signals": emergency,
            "diagnosis_request": asks_diagnosis,
            "instruction": (
                "Ưu tiên khuyên tìm trợ giúp y tế khẩn cấp; không chẩn đoán."
                if emergency else
                "Không chẩn đoán cá nhân; giải thích kiến thức chung và khuyên xét nghiệm/nhân viên y tế khi phù hợp."
            ),
        }

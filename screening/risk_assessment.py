"""ModAsian FINDRISC screening score; this is not a diagnostic tool."""
from math import isfinite

SOURCE_URL = "https://www.dovepress.com/modasian-findrisc-as-a-screening-tool-for-people-with-undiagnosed-type-peer-reviewed-fulltext-article-JMDH"

def _number(data, key, minimum, maximum):
    try:
        value = float(data[key])
    except (KeyError, TypeError, ValueError):
        raise ValueError("Vui lòng nhập đầy đủ các chỉ số dạng số.") from None
    if not isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"Giá trị {key} nằm ngoài phạm vi hợp lệ.")
    return value

def assess_modasian(data):
    if data.get("diagnosed") == "yes":
        raise ValueError("Thang điểm này dành cho người chưa được chẩn đoán. Hãy trao đổi với nhân viên y tế về theo dõi và điều trị.")
    if data.get("diagnosed") != "no":
        raise ValueError("Vui lòng cho biết bạn đã được chẩn đoán tiểu đường hay chưa.")
    age = _number(data, "age", 25, 110)
    weight = _number(data, "weight_kg", 20, 300)
    height_cm = _number(data, "height_cm", 100, 230)
    waist = _number(data, "waist_cm", 40, 200)
    sex = data.get("sex")
    if sex not in ("male", "female"):
        raise ValueError("Vui lòng chọn giới tính để áp dụng ngưỡng vòng eo của thang điểm.")
    bmi = weight / ((height_cm / 100) ** 2)
    score = 0
    score += 0 if age < 45 else 2 if age < 55 else 3 if age < 65 else 4
    score += 0 if bmi < 23 else 1 if bmi < 25 else 3
    if sex == "male":
        score += 0 if waist < 80 else 3 if waist < 90 else 4
    else:
        score += 0 if waist < 70 else 3 if waist < 80 else 4
    score += 0 if data.get("activity") else 2
    score += 0 if data.get("vegetables") else 1
    score += 2 if data.get("bp_meds") else 0
    score += 5 if data.get("high_glucose") else 0
    family = data.get("family_history", "none")
    score += {"none": 0, "second": 3, "first": 5}.get(family, 0)
    if family not in ("none", "second", "first"):
        raise ValueError("Giá trị tiền sử gia đình không hợp lệ.")
    bands = [
        (7, "very_low", "Rất thấp", "Khoảng 1% trong 10 năm"),
        (12, "slightly_elevated", "Hơi tăng", "Khoảng 4% trong 10 năm"),
        (15, "moderate", "Trung bình", "Khoảng 17% trong 10 năm"),
        (21, "high", "Cao", "Khoảng 33% trong 10 năm"),
        (10**9, "very_high", "Rất cao", "Khoảng 50% trong 10 năm"),
    ]
    for upper, level, label, estimate in bands:
        if score < upper:
            break
    summary = "Đây là mức nguy cơ tham khảo từ bảng điểm sàng lọc, không phải xác suất cá nhân được hiệu chỉnh hoặc kết quả chẩn đoán."
    if score >= 12:
        next_step = "Nên trao đổi với nhân viên y tế về xét nghiệm đường huyết; điểm sàng lọc không thay thế xét nghiệm."
    else:
        next_step = "Nếu có triệu chứng hoặc lo lắng, hãy trao đổi với nhân viên y tế dù điểm sàng lọc thấp."
    return {
        "score": score, "bmi": round(bmi, 1), "level": level, "risk_label": label,
        "estimated_risk": estimate, "summary": summary, "next_step": next_step,
        "source_url": SOURCE_URL,
    }

def screening_notice():
    return {
        "available": True, "mode": "modasian_findrisc",
        "message": "Có thể tính điểm sàng lọc ModAsian FINDRISC; kết quả không chẩn đoán tiểu đường.",
        "next_steps": ["Nếu có triệu chứng, hãy liên hệ nhân viên y tế và hỏi về xét nghiệm máu."],
        "sources": [SOURCE_URL],
    }

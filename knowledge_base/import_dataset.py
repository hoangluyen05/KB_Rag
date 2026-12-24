"""Import the local diabetes CSV into a structured, traceable KB dataset."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "diabetes_practice.csv"
OUTPUT_PATH = ROOT / "knowledge_base" / "dataset_chunks.json"
SOURCE_ID = "DIABETES_PRACTICE_DATASET"
SOURCE_NAME = "Dataset diabetes_practice.csv (dữ liệu Pima)"
SOURCE_TITLE = "Bộ dữ liệu thực hành tiểu đường"
SOURCE_URL = "/api/dataset"

FIELDS = [
    ("Pregnancies", "số lần mang thai"),
    ("Glucose", "glucose máu"),
    ("BloodPressure", "huyết áp tâm trương"),
    ("SkinThickness", "độ dày nếp gấp da"),
    ("Insulin", "insulin huyết thanh"),
    ("BMI", "BMI"),
    ("DiabetesPedigreeFunction", "chỉ số tiền sử gia đình tiểu đường"),
    ("Age", "tuổi"),
    ("Outcome", "nhãn kết quả"),
]

def build_chunks():
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != [name for name, _ in FIELDS]:
            raise ValueError(f"CSV columns do not match expected schema: {reader.fieldnames}")
        rows = list(reader)

    chunks = []
    outcome_counts = {"0": 0, "1": 0}
    zero_counts = {name: 0 for name in ("Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI")}
    for index, row in enumerate(rows, start=1):
        values = {name: float(row[name]) if name == "BMI" or name == "DiabetesPedigreeFunction" else int(row[name])
                  for name, _ in FIELDS}
        outcome = str(values["Outcome"])
        if outcome not in outcome_counts:
            raise ValueError(f"Invalid Outcome at row {index}: {outcome}")
        outcome_counts[outcome] += 1
        for field in zero_counts:
            if values[field] == 0:
                zero_counts[field] += 1
        content = "Bản ghi dataset số %d: %s. Outcome=%s (0=không, 1=có)." % (
            index, "; ".join(f"{label}: {values[name]}" for name, label in FIELDS[:-1]), outcome)
        chunks.append({
            "id": f"DIABETES_DATA_ROW_{index:04d}", "source_id": SOURCE_ID,
            "category": "dataset_records", "content_type": "dataset_record",
            "title": f"Bản ghi dataset diabetes_practice.csv #{index}",
            "content": content, "row_number": index, "record": values,
        })

    positives = outcome_counts["1"]
    negatives = outcome_counts["0"]
    zero_note = ", ".join(f"{name}: {count}" for name, count in zero_counts.items())
    summary = (
        f"Dataset diabetes_practice.csv có {len(rows)} bản ghi và 9 cột. "
        f"Outcome=1 có {positives} bản ghi ({positives / len(rows) * 100:.1f}%); "
        f"Outcome=0 có {negatives} bản ghi ({negatives / len(rows) * 100:.1f}%). "
        f"Các giá trị 0 trong các cột đo lường cần được xem xét như giá trị thiếu/không hợp lệ: {zero_note}. "
        "Outcome là nhãn của bộ dữ liệu, không phải kết quả chẩn đoán của người đang sử dụng ứng dụng. "
        "Bộ dữ liệu là mẫu thực hành có quần thể và phạm vi riêng, không đại diện cho dân số Việt Nam."
    )
    chunks.insert(0, {
        "id": "DIABETES_DATASET_PROFILE", "source_id": SOURCE_ID,
        "category": "dataset_summary", "content_type": "dataset_summary",
        "title": "Tổng quan dataset diabetes_practice.csv",
        "content": summary,
        "row_count": len(rows), "outcome_counts": outcome_counts, "zero_counts": zero_counts,
        "columns": [name for name, _ in FIELDS],
    })
    OUTPUT_PATH.write_text(json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    return chunks

if __name__ == "__main__":
    result = build_chunks()
    print(f"Imported {len(result) - 1} dataset records and generated one dataset profile chunk.")

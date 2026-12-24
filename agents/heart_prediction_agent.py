import csv
import hashlib
import math
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "heart.csv"
MODEL = ROOT / "models/heart_model.joblib"
FIELDS = "Age Sex ChestPainType RestingBP Cholesterol FastingBS RestingECG MaxHR ExerciseAngina Oldpeak ST_Slope".split()
CODES = {"Sex": ["M", "F"], "ChestPainType": ["TA", "ATA", "NAP", "ASY"],
         "RestingECG": ["Normal", "ST", "LVH"], "ExerciseAngina": ["Y", "N"],
         "ST_Slope": ["Up", "Flat", "Down"]}
# Support only the observed training envelope, not clinical reference ranges.
BOUNDS = {"Age": (28, 77), "RestingBP": (80, 200), "Cholesterol": (85, 603),
          "MaxHR": (60, 202), "Oldpeak": (-2.6, 6.2), "FastingBS": (0, 1)}
MISSING = ("RestingBP", "Cholesterol")
NOTICE = ("Điểm phân loại nhãn HeartDisease trong bộ dữ liệu thực hành. "
          "Không dùng để chẩn đoán, dự báo biến cố hoặc quyết định điều trị. "
          "Điểm thấp không loại trừ bệnh tim.")


class InvalidFields(ValueError):
    def __init__(self, errors):
        super().__init__("Vui lòng kiểm tra các trường đã nhập.")
        self.errors = errors


def encode(payload, training=False, impute=True):
    if not isinstance(payload, dict):
        raise InvalidFields({"body": "Cần một đối tượng JSON."})
    errors = {k: "Trường không được phép." for k in payload.keys() - set(FIELDS)}
    row = []
    for key in FIELDS:
        value = payload.get(key)
        if key in CODES:
            if value not in CODES[key]:
                errors[key] = "Chọn một trong các mã " + ", ".join(CODES[key])
        else:
            lo, hi = BOUNDS[key]
            try:
                if isinstance(value, bool):
                    raise ValueError
                value = float(value)
                if training and key in MISSING and value == 0:
                    if impute:
                        value = math.nan
                elif not lo <= value <= hi or (key != "Oldpeak" and not value.is_integer()):
                    raise ValueError
            except (ValueError, TypeError, OverflowError):
                errors[key] = f"Nhập {'số' if key == 'Oldpeak' else 'số nguyên'} từ {lo} đến {hi}."
        row.append(value)
    if errors:
        raise InvalidFields(errors)
    return row


def dataset():
    with CSV.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS + ["HeartDisease"]:
            raise ValueError("Sai cấu trúc heart.csv")
        rows = list(reader)
    counts = Counter(r["HeartDisease"] for r in rows)
    if set(counts) != {"0", "1"} or len({tuple(r.values()) for r in rows}) != len(rows):
        raise ValueError("Nhãn không hợp lệ hoặc có dòng trùng.")
    labels = [int(r.pop("HeartDisease")) for r in rows]
    profile = dict(row_count=len(rows), columns=FIELDS + ["HeartDisease"], outcome_counts=counts,
                   zero_counts={k: sum(float(r[k]) == 0 for r in rows) for k in MISSING},
                   sha256=hashlib.sha256(CSV.read_bytes()).hexdigest(), message=NOTICE,
                   origin="https://www.kaggle.com/datasets/fedesoriano/heart-failure-prediction")
    return rows, labels, profile


@lru_cache(maxsize=1)
def artifact(path, modified):
    import joblib
    data = joblib.load(path)
    if (data["features"] != FIELDS or 1 not in data["pipeline"].classes_
            or not {"model", "threshold", "metrics", "dataset"} <= data.keys()):
        raise ValueError("Sai cấu trúc mô hình")
    return data


class HeartPredictionAgent:
    model_path = MODEL

    def load(self):
        try:
            return artifact(self.model_path, self.model_path.stat().st_mtime_ns)
        except Exception as exc:
            raise RuntimeError("Mô hình tim chưa sẵn sàng. Hãy chạy scripts/train_heart_model.py.") from exc

    def ready(self):
        try:
            self.load()
            return True
        except RuntimeError:
            return False

    def run(self, payload):
        row = encode(payload)
        data = self.load()
        import numpy as np
        model = data["pipeline"]
        score = float(model.predict_proba(np.asarray([row], dtype=object))[0, list(model.classes_).index(1)])
        return dict(agent="HeartPredictionAgent", status="predicted", score_class_1=score,
                    predicted_class=int(score >= data["threshold"]), threshold=data["threshold"],
                    model=data["model"], metrics=data["metrics"], dataset_rows=data["dataset"]["row_count"],
                    notice=NOTICE, sources=[])
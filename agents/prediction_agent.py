"""Deep-learning inference agent for the local practice dataset."""
from pathlib import Path
import math

FEATURES = [
    "Pregnancies", "Glucose", "BloodPressure", "SkinThickness",
    "Insulin", "BMI", "DiabetesPedigreeFunction", "Age",
]
LIMITS = {
    "Pregnancies": (0, 30), "Glucose": (0, 400), "BloodPressure": (0, 200),
    "SkinThickness": (0, 120), "Insulin": (0, 1000), "BMI": (0, 100),
    "DiabetesPedigreeFunction": (0, 5), "Age": (21, 120),
}
MISSING_ZERO_FEATURES = {"Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"}

class PredictionAgent:
    def __init__(self, model_path=None):
        self.model_path = Path(model_path) if model_path else (
            Path(__file__).resolve().parents[1] / "models" / "diabetes_mlp.joblib"
        )

    def run(self, payload):
        if not self.model_path.exists():
            raise FileNotFoundError(
                "Chưa có mô hình DL. Chạy: python scripts/train_dl_model.py"
            )
        row = []
        for feature in FEATURES:
            try:
                value = float(payload[feature])
            except (KeyError, TypeError, ValueError):
                raise ValueError(f"Vui lòng nhập giá trị hợp lệ cho {feature}.") from None
            low, high = LIMITS[feature]
            if not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f"{feature} phải nằm trong khoảng {low}–{high}.")
            row.append(float("nan") if feature in MISSING_ZERO_FEATURES and value == 0 else value)

        # Load only the project-generated artifact. Never accept a model path from a request.
        try:
            import joblib
        except ImportError:
            raise RuntimeError("Thiếu scikit-learn/joblib. Cài dependencies bằng pip install -r requirements.txt.") from None
        artifact = joblib.load(self.model_path)
        probability = float(artifact["model"].predict_proba([row])[0][1])
        return {
            "agent": "PredictionAgent",
            "status": "predicted",
            "outcome_probability": round(probability * 100, 1),
            "label": "Outcome=1 theo mô hình" if probability >= 0.5 else "Outcome=0 theo mô hình",
            "model": artifact.get("model_name", "MLPClassifier"),
            "dataset_rows": artifact.get("dataset_rows", 768),
            "metrics": artifact.get("evaluation", {}),
            "notice": (
                "Đây là điểm đầu ra của mô hình học từ dataset Pima, không phải xác suất nguy cơ "
                "đã hiệu chỉnh cho cá nhân, không phải chẩn đoán và không thay thế xét nghiệm/y tế."
            ),
        }

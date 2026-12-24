"""Train and save a small MLP model from diabetes_practice.csv."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "diabetes_practice.csv"
MODEL_PATH = ROOT / "models" / "diabetes_mlp.joblib"
FEATURES = [
    "Pregnancies", "Glucose", "BloodPressure", "SkinThickness",
    "Insulin", "BMI", "DiabetesPedigreeFunction", "Age",
]
ZERO_IS_MISSING = {"Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"}

def main():
    try:
        import joblib
        import numpy as np
        from sklearn.impute import SimpleImputer
        from sklearn.metrics import accuracy_score, balanced_accuracy_score, roc_auc_score
        from sklearn.model_selection import train_test_split
        from sklearn.neural_network import MLPClassifier
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler
    except ImportError as exc:
        raise SystemExit("Thiếu dependency ML. Chạy: python -m pip install -r requirements.txt") from exc

    with CSV_PATH.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        required = FEATURES + ["Outcome"]
        if reader.fieldnames != required:
            raise SystemExit(f"Schema CSV không đúng. Cần các cột: {required}")
        rows = list(reader)

    x, y = [], []
    for row in rows:
        values = [float(row[name]) for name in FEATURES]
        values = [np.nan if name in ZERO_IS_MISSING and value == 0 else value
                  for name, value in zip(FEATURES, values)]
        x.append(values)
        y.append(int(row["Outcome"]))
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=int)
    if set(np.unique(y)) != {0, 1}:
        raise SystemExit("Outcome phải có đủ hai lớp 0 và 1.")

    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, random_state=42, stratify=y
    )
    pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("mlp", MLPClassifier(
            hidden_layer_sizes=(12, 6), activation="relu", solver="adam",
            alpha=0.01, learning_rate_init=0.003, max_iter=1200,
            early_stopping=True, validation_fraction=0.15,
            n_iter_no_change=30, random_state=42,
        )),
    ])
    pipeline.fit(x_train, y_train)
    test_probability = pipeline.predict_proba(x_test)[:, 1]
    test_prediction = (test_probability >= 0.5).astype(int)
    evaluation = {
        "holdout_rows": int(len(y_test)),
        "accuracy": round(float(accuracy_score(y_test, test_prediction)), 3),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_test, test_prediction)), 3),
        "roc_auc": round(float(roc_auc_score(y_test, test_probability)), 3),
        "note": "Một lần chia train/test nội bộ; không phải xác nhận lâm sàng hay đánh giá trên người Việt Nam.",
    }

    # Refit preprocessing and network on all available rows after recording holdout metrics.
    pipeline.fit(x, y)
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({
        "model": pipeline,
        "model_name": "MLPClassifier (12, 6)",
        "features": FEATURES,
        "dataset_rows": int(len(y)),
        "evaluation": evaluation,
        "target": "Outcome",
        "zero_as_missing": sorted(ZERO_IS_MISSING),
    }, MODEL_PATH)
    (MODEL_PATH.parent / "diabetes_mlp_metrics.json").write_text(
        json.dumps(evaluation, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({"model": str(MODEL_PATH), "evaluation": evaluation}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()

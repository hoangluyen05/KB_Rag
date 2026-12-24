"""Internal holdout evaluation. Never refit on test rows."""
import json
import sys
from pathlib import Path
import joblib
import numpy as np
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (balanced_accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agents.heart_prediction_agent import MODEL, CODES, FIELDS, dataset, encode

SEED = 42
THRESHOLD = 0.5


def main():
    rows, labels, profile = dataset()
    y = np.asarray(labels)
    train, test = train_test_split(np.arange(len(y)), stratify=y, test_size=.2, random_state=SEED)
    X = np.asarray([encode(r, training=True) for r in rows], dtype=object)
    raw = np.asarray([encode(r, training=True, impute=False) for r in rows], dtype=object)
    prep = ColumnTransformer([
        ("numeric", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
         [i for i, k in enumerate(FIELDS) if k not in CODES]),
        ("codes", OneHotEncoder(handle_unknown="ignore"), [FIELDS.index(k) for k in CODES])
    ])
    models = [LogisticRegression(max_iter=1000), MLPClassifier(hidden_layer_sizes=(16, 8),
              early_stopping=True, max_iter=600, random_state=SEED)]
    pipelines = {type(m).__name__: make_pipeline(prep, m) for m in models}
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)

    def auc(pipe, values):
        return float(cross_val_score(pipe, values[train], y[train], scoring="roc_auc",
                                     cv=cv, error_score="raise").mean())

    scores = {name: auc(pipe, X) for name, pipe in pipelines.items()}
    name = max(scores, key=scores.get)
    pipe = pipelines[name]
    baseline = auc(pipe, raw)
    pipe.fit(X[train], y[train])
    prob = pipe.predict_proba(X[test])[:, list(pipe.classes_).index(1)]
    pred = (prob >= THRESHOLD).astype(int)
    truth = y[test]
    matrix = confusion_matrix(truth, pred, labels=[0, 1])
    metrics = dict(roc_auc=float(roc_auc_score(truth, prob)),
                   balanced_accuracy=float(balanced_accuracy_score(truth, pred)),
                   precision=float(precision_score(truth, pred)), recall=float(recall_score(truth, pred)),
                   specificity=float(recall_score(truth, pred, pos_label=0)),
                   f1=float(f1_score(truth, pred)), confusion_matrix=matrix.tolist())
    meta = dict(model=name, features=FIELDS, positive_class=1, threshold=THRESHOLD, dataset=profile,
                train_rows=len(train), holdout_rows=len(test), seed=SEED, metrics=metrics,
                cv_auc=scores, selected_cv_auc_keep_zeros=baseline,
                versions=dict(sklearn=sklearn.__version__, numpy=np.__version__, joblib=joblib.__version__))
    MODEL.parent.mkdir(exist_ok=True)
    joblib.dump(dict(meta, pipeline=pipe), MODEL)
    MODEL.with_name("heart_metrics.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf8")
    print(name, scores, baseline, metrics)


if __name__ == "__main__":
    main()
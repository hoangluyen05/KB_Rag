import unittest
from pathlib import Path
from unittest.mock import patch
import joblib
import numpy as np
from app import app, orchestrator, store
from agents.heart_prediction_agent import MODEL, encode
from agents.safety_agent import SafetyAgent
from rag.retrieval import retrieve

SAMPLE = dict(Age=40, Sex="M", ChestPainType="ATA", RestingBP=140, Cholesterol=289,
              FastingBS=0, RestingECG="Normal", MaxHR=172, ExerciseAngina="N",
              Oldpeak=-2.6, ST_Slope="Up")


class HeartTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def predict(self, data):
        return self.client.post("/api/predict/heart", json=data)

    def test_real_pipeline(self):
        response = self.predict(SAMPLE)
        self.assertEqual(response.status_code, 200)
        d = response.json
        model = joblib.load(MODEL)["pipeline"]
        prob = model.predict_proba(np.array([encode(SAMPLE)], dtype=object))[0, list(model.classes_).index(1)]
        self.assertAlmostEqual(prob, d["score_class_1"])
        self.assertEqual(int(prob >= d["threshold"]), d["predicted_class"])
        self.assertEqual(len(d["sources"]), len(d["context"]))
        self.assertTrue(d["sources"])
        self.assertEqual(self.client.get("/api/dataset/heart").json["row_count"], 918)

    def test_invalid_fields(self):
        for key, value in (("HeartDisease", 1), ("Age", None), ("Sex", "A"), ("Oldpeak", float("nan")),
                           ("MaxHR", float("inf")), ("Cholesterol", 0), ("RestingBP", 0),
                           ("FastingBS", False), ("ST_Slope", "X"), ("Age", 42.5)):
            with self.subTest(key=key):
                response = self.predict({**SAMPLE, key: value})
                self.assertEqual(response.status_code, 400)
                self.assertIn(key, response.json["errors"])
        self.assertIn("Sex", self.predict({}).json["errors"])

    def test_model_unavailable(self):
        with patch.object(orchestrator.heart, "model_path", Path("absent.joblib")):
            self.assertEqual(self.predict(SAMPLE).status_code, 503)
            self.assertFalse(orchestrator.heart.ready())

    def test_no_kb(self):
        with patch("agents.orchestrator.retrieve", side_effect=OSError):
            self.assertEqual(self.predict(SAMPLE).json["sources"], [])

    def test_domains(self):
        with patch.object(store, "search_chunks", return_value=[]), patch.object(store, "lookup", return_value=[]), patch("rag.generation.requests.post", side_effect=OSError):
            for q, domain, expected in [
                ("ECG là gì?", "heart", "nhlbi.nih.gov"),
                ("Phòng ngừa bệnh tim", "heart", "who.int"),
                ("FastingBS là gì?", "heart", "/api/dataset/heart"),
                ("Triệu chứng tiểu đường", "diabetes", "who.int"),
                ("Tiểu đường liên quan bệnh tim thế nào?", "both", "cdc.gov")]:
                d = self.client.post("/api/chat", json={"question": q}).json
                self.assertEqual(d["disease"], domain)
                self.assertTrue(any(expected in s["url"] for s in d["sources"]))
                self.assertFalse(d["llm_used"])
                if domain == "both":
                    self.assertEqual(len(d["sources"]), 2)
            d = self.client.post("/api/chat", json={"question": "Phòng ngừa thế nào?", "disease": "heart"}).json
            self.assertEqual(d["disease"], "heart")
        for domain in ("diabetes", "heart"):
            hits = retrieve("nguy cơ", 10, domain)
            self.assertTrue(hits)
            self.assertTrue(all(c["disease"] == domain for c in hits))

    def test_emergency_bypasses_models(self):
        with patch.object(orchestrator.retriever, "run", side_effect=AssertionError), patch.object(orchestrator.responder, "run", side_effect=AssertionError):
            for q in ["Tôi đang đau ngực, khó thở", "Tôi không đau ngực nhưng đang khó thở", "Toi dang dau that nguc", "Tôi đang bị bóp nghẹt ngực"]:
                d = self.client.post("/api/chat", json={"question": q}).json
                self.assertTrue(d["urgent"])
                self.assertIn("cấp cứu", d["answer"])
        for q in ["Nếu tôi bị đau ngực thì sao?", "Đau ngực là gì?", "Tôi không đau ngực và khó thở", "Khó thở có phải dấu hiệu bệnh tim?"]:
            self.assertFalse(SafetyAgent().run(q)["emergency_signals"])

    def test_diabetes_regression(self):
        data = dict(Age=45, BMI=25, Glucose=120, Pregnancies=1, BloodPressure=80, SkinThickness=25,
                    Insulin=100, DiabetesPedigreeFunction=0.4)
        self.assertIn("outcome_probability", self.client.post("/api/predict", json=data).json)
        form = dict(age=45, sex="male", weight_kg=60, height_cm=160, waist_cm=80,
                    diagnosed="no", family_history="none")
        self.assertIn("score", self.client.post("/api/screening/assess", json=form).json)
        self.assertTrue(self.client.get("/api/dataset").json["available"])
import unittest
from screening.risk_assessment import screening_notice

class SafetyTest(unittest.TestCase):
    def test_screening_is_available_but_not_diagnostic(self):
        result = screening_notice()
        self.assertTrue(result["available"])
        self.assertEqual(result["mode"], "modasian_findrisc")
        self.assertIn("không chẩn đoán", result["message"])

if __name__ == "__main__": unittest.main()

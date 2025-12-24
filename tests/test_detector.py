import unittest
from language_detection_tool.detector import Detector

class TestDetector(unittest.TestCase):
    def setUp(self):
        self.detector = Detector()

    def test_english_simple(self):
        text = "This is a simple English sentence."
        result = self.detector.detect(text)
        self.assertEqual(result["primary_language"], "en")
        self.assertEqual(result["script"], "latin")

    def test_hindi_devanagari(self):
        text = "आज बहुत काम है"
        result = self.detector.detect(text)
        self.assertEqual(result["primary_language"], "hi")
        self.assertEqual(result["script"], "devanagari")

    def test_hinglish(self):
        text = "aaj mood off hai yaar"
        result = self.detector.detect(text)
        self.assertEqual(result["primary_language"], "hinglish")
        self.assertEqual(result["script"], "latin")

    def test_mixed_script(self):
        text = "Mood off hai 😩 आज"
        result = self.detector.detect(text)
        # Expect mixed script, likely mixed language or just mixed script
        self.assertEqual(result["script"], "mixed")
        self.assertTrue(result["primary_language"] in ["mixed", "hi", "hinglish"])
    
    def test_short_trap(self):
        text = "ok"
        result = self.detector.detect(text)
        # "ok" is in english stopwords, so it should be detected as english
        self.assertEqual(result["primary_language"], "en")
    
    def test_numbers_noise(self):
        text = "12345 !!!"
        result = self.detector.detect(text)
        self.assertEqual(result["script"], "other") # Or other if no latin/dev chars
        self.assertEqual(result["primary_language"], "unknown")

    def test_korean_script(self):
        text = "너무 피곤해"
        result = self.detector.detect(text)
        self.assertEqual(result["script"], "other")
        self.assertEqual(result["primary_language"], "unknown")
    
    def test_hinglish_spelling(self):
        text = "muje headache h"
        result = self.detector.detect(text)
        self.assertEqual(result["primary_language"], "hinglish")

if __name__ == '__main__':
    unittest.main()

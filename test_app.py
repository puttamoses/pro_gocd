import json
import unittest
from app import respond

class AppTest(unittest.TestCase):
    def test_pages(self):
        self.assertEqual(respond("/health")[2], b"ok")
        self.assertIn(b"Christmas Quiz", respond("/")[2])
        self.assertEqual(respond("/nope")[0], 404)

    def test_questions(self):
        for _, text, options, answer in json.loads(respond("/questions")[2]):
            self.assertTrue(text and 0 <= answer < len(options))

if __name__ == "__main__":
    unittest.main()

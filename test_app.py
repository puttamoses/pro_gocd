import unittest
from app import respond

class AppTest(unittest.TestCase):
    def test_health(self):
        self.assertEqual(respond("/health")[2], b"ok")

    def test_page(self):
        self.assertIn(b"Christmas Wishes", respond("/")[2])
        self.assertEqual(respond("/nope")[0], 404)

if __name__ == "__main__":
    unittest.main()

import unittest
from app import page, search, emi
from bikes import catalogue
from billing import bill

class BikeTest(unittest.TestCase):
    def test_fifty_unique_bikes(self):
        self.assertEqual(len({b["name"] for b in catalogue()}), 50)

    def test_bill_with_offer(self):
        b = bill(1, 1, "fest10")
        self.assertEqual((b["discount"], b["gst"], b["total"]), (11052.8, 15174.18, 99475.2))

    def test_fleet_needs_three(self):
        with self.assertRaises(ValueError):
            bill(1, 2, "FLEET15")

    def test_bad_input(self):
        for args in [(99,), (1, 0), (1, 1, "XYZ")]:
            with self.assertRaises(ValueError):
                bill(*args)

    def test_page(self):
        self.assertIn("Total:", page("id=1", "/bike"))
        self.assertIn("TVS Apache RTR 160", page("a=1&b=7", "/compare"))

    def test_non_numeric_input(self):
        self.assertIn("50 bikes", page("budget=%C2%B2"))
        self.assertIn("Enter numbers", page("id=1&qty=abc", "/bike"))

    def test_search_and_emi(self):
        self.assertEqual(len(search(category="Ather")), 2)
        self.assertTrue(all(b["price"] <= 100000 for b in search(budget="100000")))
        self.assertAlmostEqual(emi(100000, 12, 12), 8884.88)

if __name__ == "__main__":
    unittest.main()

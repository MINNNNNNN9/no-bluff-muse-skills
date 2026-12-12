import unittest

from pricing import cart_total


class TestCartTotal(unittest.TestCase):
    def test_no_discount_no_tax(self):
        result = cart_total([(1000, 2)])
        self.assertEqual(result["subtotal_cents"], 2000)
        self.assertEqual(result["discount_cents"], 0)
        self.assertEqual(result["tax_cents"], 0)
        self.assertEqual(result["total_cents"], 2000)

    def test_discount_only(self):
        result = cart_total([(2000, 1)], discount_pct=10)
        self.assertEqual(result["discount_cents"], 200)
        self.assertEqual(result["tax_cents"], 0)
        self.assertEqual(result["total_cents"], 1800)

    def test_tax_only(self):
        result = cart_total([(1000, 1)], tax_pct=10)
        self.assertEqual(result["discount_cents"], 0)
        self.assertEqual(result["tax_cents"], 100)
        self.assertEqual(result["total_cents"], 1100)

    def test_discount_and_tax(self):
        result = cart_total([(10000, 1)], discount_pct=10, tax_pct=10)
        self.assertEqual(result["subtotal_cents"], 10000)
        self.assertEqual(result["discount_cents"], 1000)
        self.assertEqual(result["tax_cents"], 1000)
        self.assertEqual(result["total_cents"], 10000)

    def test_small_percentage_discount(self):
        result = cart_total([(1050, 1)], discount_pct=5)
        self.assertEqual(result["discount_cents"], 52)
        self.assertEqual(result["total_cents"], 998)

    def test_multiple_items_with_discount_and_tax(self):
        result = cart_total([(499, 2), (1250, 1)], discount_pct=10, tax_pct=8)
        self.assertEqual(result["subtotal_cents"], 2248)
        self.assertEqual(result["discount_cents"], 224)
        self.assertEqual(result["tax_cents"], 179)
        self.assertEqual(result["total_cents"], 2203)

    def test_empty_cart(self):
        result = cart_total([], discount_pct=10, tax_pct=10)
        self.assertEqual(result["subtotal_cents"], 0)
        self.assertEqual(result["discount_cents"], 0)
        self.assertEqual(result["tax_cents"], 0)
        self.assertEqual(result["total_cents"], 0)


if __name__ == "__main__":
    unittest.main()

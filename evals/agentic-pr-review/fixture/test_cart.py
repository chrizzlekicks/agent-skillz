"""Run the fixture suite with: python3 -m unittest"""

import unittest

import cart


class CartTests(unittest.TestCase):
    def test_subtotal_counts_quantities(self):
        self.assertEqual(cart.subtotal([(1200, 2), (300, 1)]), 2700)

    def test_subtotal_rejects_none(self):
        with self.assertRaises(TypeError):
            cart.subtotal(None)

    def test_shipping_accepts_iterator(self):
        self.assertEqual(cart.shipping(iter([(2000, 1)])), 500)

    def test_shipping_below_threshold(self):
        self.assertEqual(cart.shipping([(2000, 1)]), 500)

    def test_shipping_above_threshold(self):
        self.assertEqual(cart.shipping([(6000, 1)]), 0)

    def test_total_includes_shipping(self):
        self.assertEqual(cart.total([(2000, 1)]), 2500)

    def test_qualifies_for_free_shipping(self):
        self.assertTrue(cart.qualifies_for_free_shipping([(6000, 1)]))
        self.assertFalse(cart.qualifies_for_free_shipping([(2000, 1)]))

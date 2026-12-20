import unittest

from kdp_check import check, gutter_min_in, latex_geometry


class TestKdpCheck(unittest.TestCase):
    def test_site_worked_example(self):
        # BookTemplatesPro calculator: 264 cream pages -> 0.660 in / 16.76 mm.
        result = check(264, "cream", 6, 9)
        self.assertEqual(result["spine_in"], 0.66)
        self.assertEqual(result["spine_mm"], 16.76)

    def test_gutter_bands(self):
        self.assertEqual(gutter_min_in(100), 0.375)
        self.assertEqual(gutter_min_in(151), 0.5)
        self.assertEqual(gutter_min_in(300), 0.5)
        self.assertEqual(gutter_min_in(301), 0.625)
        self.assertEqual(gutter_min_in(828), 0.875)

    def test_cover_canvas_includes_bleed_and_spine(self):
        result = check(264, "cream", 6, 9)
        # 0.125 + 6 + 0.66 + 6 + 0.125 = 12.91 wide; 0.125 + 9 + 0.125 high.
        self.assertEqual(result["cover_canvas_in"], [12.91, 9.25])

    def test_white_is_thinner_than_cream(self):
        self.assertLess(
            check(300, "white", 6, 9)["spine_in"],
            check(300, "cream", 6, 9)["spine_in"],
        )

    def test_warnings(self):
        self.assertTrue(any("79" in w for w in check(60, "cream", 6, 9)["warnings"]))
        self.assertTrue(any("Odd" in w for w in check(201, "cream", 6, 9)["warnings"]))
        self.assertEqual(check(264, "cream", 6, 9)["warnings"], [])

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            check(0, "cream", 6, 9)
        with self.assertRaises(ValueError):
            check(200, "cardstock", 6, 9)

    def test_latex_geometry_mentions_spine(self):
        text = latex_geometry(check(264, "cream", 6, 9))
        self.assertIn("geometry", text)
        self.assertIn("0.6600in", text)


if __name__ == "__main__":
    unittest.main()

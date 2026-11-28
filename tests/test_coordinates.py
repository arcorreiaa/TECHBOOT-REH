import unittest

from rag.coordinates import parse_rotaer_coordinates


class TestCoordinates(unittest.TestCase):
    def test_sdec(self):
        p = parse_rotaer_coordinates("08 03 56S/034 53 48W")
        self.assertIsNotNone(p)
        lat, lon = p
        self.assertAlmostEqual(lat, -8.065556, places=4)
        self.assertAlmostEqual(lon, -34.896667, places=4)

    def test_sn9f_decimal_seconds(self):
        p = parse_rotaer_coordinates("08 07 07.51S/034 54 55.50W")
        self.assertIsNotNone(p)


if __name__ == "__main__":
    unittest.main()
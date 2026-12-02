import unittest

from rag.coordinates import coords_for_heliport, parse_rotaer_coordinates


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

    def test_aerocopilot_decimal_coordinates(self):
        heliport = {
            "icao": "SI6X",
            "nome": "ACHÉ Pernambuco",
            "latitude": -8.275556,
            "longitude": -34.996667,
        }
        coords = coords_for_heliport(heliport)
        self.assertIsNotNone(coords)
        lat, lon, label = coords
        self.assertEqual((lat, lon), (-8.275556, -34.996667))
        self.assertEqual(label, "SI6X — ACHÉ Pernambuco")


if __name__ == "__main__":
    unittest.main()
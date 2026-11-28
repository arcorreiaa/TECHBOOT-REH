import unittest

from ui.tts import markdown_to_speech


class TestTtsPlain(unittest.TestCase):
    def test_strips_markdown(self):
        raw = "### SDEC\n\n**Coordenadas:** `08 03 56S`"
        plain = markdown_to_speech(raw)
        self.assertIn("SDEC", plain)
        self.assertNotIn("###", plain)
        self.assertNotIn("`", plain)


if __name__ == "__main__":
    unittest.main()
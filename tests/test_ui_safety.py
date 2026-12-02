import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote

import streamlit as st
from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parent.parent / "app.py"


class TestUiSafety(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {"GROQ_API_KEY": "", "OPENAI_API_KEY": ""})
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def test_warning_on_page_and_assistant_response_including_speech(self):
        with patch("ui.tts.render_tts_controls") as tts:
            app = AppTest.from_file(str(APP), default_timeout=15).run()
            self.assertFalse(app.exception)
            self.assertTrue(any("não contata o CTA" in w.value for w in app.warning))

            app.chat_input[0].set_value("olá").run()
            self.assertFalse(app.exception)
            response = app.chat_message[-1]
            self.assertTrue(any("Dados didáticos" in c.value for c in response.caption))
            self.assertIn("Dados didáticos", tts.call_args.args[0])

    def test_map_warning_for_single_and_multiple_pins(self):
        payloads = [
            {"map_lat": -8.0, "map_lon": -34.0, "map_label": "Exemplo"},
            {"map_pins": [
                {"lat": -8.0, "lon": -34.0, "label": "A"},
                {"lat": -8.1, "lon": -34.1, "label": "B"},
            ]},
            {"map_pins": [
                {"lat": -8.0, "lon": -34.0, "label": "A"},
                {"lat": -8.0, "lon": -34.0, "label": "B"},
            ]},
        ]
        for payload in payloads:
            with self.subTest(payload=payload):
                app = AppTest.from_file(str(APP), default_timeout=15)
                app.session_state["messages"] = [
                    {"role": "assistant", "content": "Exemplo", "json_out": payload}
                ]
                with patch("ui.maps.st.pydeck_chart", wraps=st.pydeck_chart) as render_chart:
                    app.run()
                self.assertEqual(render_chart.call_args.kwargs["height"], 300)
                self.assertEqual(render_chart.call_args.kwargs["width"], 600)
                self.assertFalse(app.exception)
                self.assertTrue(any(
                    "Mapa didático" in w.value and "não use" in w.value
                    for w in app.chat_message[0].warning
                ))
                charts = app.get("deck_gl_json_chart")
                self.assertEqual(len(charts), 1)
                spec = json.loads(charts[0].proto.json)
                style = json.loads(unquote(spec["mapStyle"].split(",", 1)[1]))
                self.assertEqual(
                    style["sources"]["osm"]["tiles"],
                    ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
                )
                expected_pins = payload.get("map_pins") or [
                    {"lat": payload["map_lat"], "lon": payload["map_lon"],
                     "label": payload["map_label"], "icao": ""}
                ]
                self.assertEqual(spec["layers"][0]["data"], expected_pins)
                self.assertTrue(any("OpenStreetMap" in c.value for c in app.chat_message[0].caption))
                if len({(p["lat"], p["lon"]) for p in expected_pins}) == 1:
                    self.assertEqual(spec["initialViewState"]["zoom"], 15)
                else:
                    self.assertAlmostEqual(spec["initialViewState"]["latitude"], -8.05)
                    self.assertAlmostEqual(spec["initialViewState"]["longitude"], -34.05)
                    self.assertLess(spec["initialViewState"]["zoom"], 15)

    def test_handoff_is_simulated_and_session_can_be_reset(self):
        with patch("ui.tts.render_tts_controls") as tts:
            app = AppTest.from_file(str(APP), default_timeout=15).run()
            app.chat_input[0].set_value("transferir para o controle humano agora").run()
            self.assertFalse(app.exception)
            self.assertTrue(app.session_state["handoff"])
            self.assertTrue(any("nenhuma transferência" in e.value for e in app.sidebar.error))
            self.assertTrue(any(
                "CTA não foi contatado" in e.value for e in app.chat_message[-1].error
            ))
            self.assertIn("CTA não foi contatado", tts.call_args.args[0])
            self.assertNotIn("Transferindo sessão", app.chat_message[-1].markdown[0].value)

            app.chat_input[0].set_value("outra pergunta").run()
            self.assertFalse(app.exception)
            self.assertTrue(any("nenhuma transferência" in w.value for w in app.warning))
            self.assertEqual(len(app.session_state["messages"]), 2)

            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertFalse(app.session_state["handoff"])
            self.assertEqual(app.session_state["messages"], [])


if __name__ == "__main__":
    unittest.main()

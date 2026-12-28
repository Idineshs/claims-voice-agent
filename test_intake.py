# © 2026 Dinesan Salimkumar. All rights reserved for original contributions.
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from streamlit.testing.v1 import AppTest
from intake import Details, Transcript, draft, process, sample
from pydantic import ValidationError


class Intake(unittest.TestCase):
    def setUp(self):
        self.details = {k:sample()[k] for k in Details.model_fields}
        self.text = Transcript(**{k:sample()[k] for k in Transcript.model_fields})

    def test_priorities(self):
        for injury in ("yes", "no", "unknown"):
            for vehicle in ("yes", "no", "unknown"):
                self.details.update(injuries_reported=injury, vehicle_undrivable=vehicle)
                expected = {"yes":["HIGH"]*3, "no":["HIGH","STANDARD","REVIEW"],
                            "unknown":["HIGH","REVIEW","REVIEW"]}
                self.assertEqual(draft(self.text, Details(**self.details))["priority"],
                                 expected[injury][["yes","no","unknown"].index(vehicle)])

    def test_invalid(self):
        self.details["injuries_reported"] = "maybe"
        with self.assertRaises(ValidationError):
            Details(**self.details)

    @patch("google.genai.Client")
    def test_voice_chain(self, client):
        call = client.return_value.__enter__.return_value.models.generate_content
        call.side_effect = [SimpleNamespace(text=item.model_dump_json())
                            for item in (self.text, Details(**self.details))]
        self.assertEqual(process(b"test", "dummy", "mock"), sample())
        self.assertEqual(call.call_count, 2)

    def test_queue(self):
        app = AppTest.from_file("app.py").run(timeout=15)
        self.assertFalse(app.exception)
        app.button[0].click().run()
        self.assertEqual(app.metric[0].value, "REVIEW")
        app.sidebar.button[0].click().run()
        self.assertFalse(app.session_state["queue"])

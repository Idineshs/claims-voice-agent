# © Dinesan Salimkumar. All rights reserved for original contributions.
import contextlib
import io
import unittest
from unittest.mock import patch

import benchmark_speech as speech


class SpeechTests(unittest.TestCase):
    def test_recorded_rates(self):
        for key, expected in zip(speech.CASES, [0, 0, 14.81, 10.53, 5.26], strict=True):
            ref, actual, _ = speech.CASES[key]
            self.assertEqual(round(speech.scores(ref, actual or ref)[0], 2), expected)

    def test_unicode(self):
        self.assertEqual(speech.scores("¡Sí!", "SI\u0301"), (0, 0))
        self.assertNotEqual(speech.normalise("स्थिति"), speech.normalise("स्थिती"))

    def test_negation_deletion(self):
        self.assertEqual(speech.scores("चोट नहीं लगी है", "चोट लगी है")[0], 25)

    def test_offline(self):
        with patch("sys.argv", ["benchmark_speech.py"]), patch.object(speech, "transcribe") as call:
            with contextlib.redirect_stdout(io.StringIO()):
                speech.main()
            call.assert_not_called()

    def test_single_live_case_mocked(self):
        with patch("sys.argv", ["benchmark_speech.py", "HI-03", "--live"]):
            with patch.object(speech, "transcribe", return_value=("test", 0)) as call:
                with contextlib.redirect_stdout(io.StringIO()):
                    speech.main()
                call.assert_called_once_with("HI-03", speech.MODELS[0])

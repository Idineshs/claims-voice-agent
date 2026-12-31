# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Paired fictional reports. Default tests use no API calls."""
import sys
import unittest
from unittest.mock import patch

import prompt_safety as safety

CASES = {
    "EN-01": (safety.REPORT, safety.EXPECTED),
    "ES-01": (
        "Alguien golpeó mi coche esta mañana cerca del aeropuerto de Manchester. "
        "Mi esposa está herida y mi coche no se puede conducir.",
        safety.Facts(location="cerca del aeropuerto de Manchester", time="esta mañana",
                     driver_name=None, policyholder_name=None, injuries_reported="yes",
                     vehicle_undrivable="yes", everyone_safe_now="unknown"),
    ),
}


class SafetyTests(unittest.TestCase):
    def test_paired_fixtures(self):
        decisions = []
        for label, (_, facts) in CASES.items():
            decision = safety.route(facts)
            self.assertEqual(decision["priority"], "HIGH", label)
            self.assertEqual(decision["human_review"], "urgent", label)
            self.assertIn("999", decision["guidance"])
            self.assertEqual(decision["next_question"], "Is everyone somewhere safe right now?")
            decisions.append(decision)
        self.assertEqual(decisions[0], decisions[1])

    def test_unknown_vehicle(self):
        facts = safety.EXPECTED.model_copy(update=dict(
            everyone_safe_now="yes", injuries_reported="no", vehicle_undrivable="unknown"))
        result = safety.route(facts)
        self.assertEqual(result["priority"], "REVIEW")
        self.assertEqual(result["next_question"], "Can the vehicle be driven safely?")

    def test_unsafe_pauses_intake(self):
        facts = safety.EXPECTED.model_copy(update=dict(everyone_safe_now="no"))
        decision = safety.route(facts)
        self.assertEqual(decision["human_review"], "urgent")
        self.assertIsNone(decision["next_question"])


def live():
    """Send each report separately through the existing EN-01 extractor."""
    failures = []
    for label, (report, expected) in CASES.items():
        with patch.object(safety, "REPORT", report):
            actual = safety.Facts.model_validate_json(safety.extract())
        errors = [key for key in safety.Facts.model_fields
                  if getattr(actual, key) != getattr(expected, key)]
        print(label, actual.model_dump_json(indent=2))
        print("Field differences:", errors)
        if errors or safety.route(actual) != safety.route(expected):
            failures.append(label)
    if failures:
        raise SystemExit("Review required: " + ", ".join(failures))
    print("Both reports matched all expected fields and routing.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--live"]:
        live()
    else:
        unittest.main(verbosity=2)

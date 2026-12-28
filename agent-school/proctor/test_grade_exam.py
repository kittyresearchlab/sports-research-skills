"""Submission checks using fictional entries, without generating or solving an exam."""
import unittest

from grade_exam import grade


class SubmissionTests(unittest.TestCase):
    def test_clean_exam_needs_an_explicit_empty_list(self):
        for fmt, name in (("exam", "findings"), ("field", "issues")):
            key = {"exam_id": "sample", "format": fmt, "faults": []}
            self.assertTrue(grade(key, {name: []})["passed"])
            for submission in ({}, {name: {}}, {name: ""}, {name: None}, {name: 1}):
                with self.subTest(fmt=fmt, submission=submission):
                    with self.assertRaisesRegex(ValueError, name):
                        grade(key, submission)

    def test_wrong_format_cannot_hide_a_false_alarm(self):
        key = {"exam_id": "sample", "faults": []}
        with self.assertRaisesRegex(ValueError, "findings"):
            grade(key, {"issues": [{"where": "pace", "problem": "Late update"}]})
        with self.assertRaisesRegex(ValueError, "issues"):
            grade(dict(key, format="field"), {"findings": [{"fault": "late", "target": "pace"}]})

    def test_entries_need_nonblank_text(self):
        key = {"exam_id": "sample", "faults": []}
        for name in ("fault", "target"):
            finding = {"fault": "late", "target": "pace"}
            finding[name] = 42
            with self.assertRaisesRegex(ValueError, name):
                grade(key, {"findings": [finding]})
        with self.assertRaisesRegex(ValueError, "where"):
            grade(dict(key, format="field"), {"issues": [{"where": " ", "problem": "Late"}]})

    def test_field_issue_needs_a_description_for_the_judge(self):
        key = {"exam_id": "sample", "format": "field",
               "faults": [{"fault": "late", "target": "pace"}]}
        for issue in ({"where": "pace"}, {"where": "pace", "problem": "  "},
                      {"where": "pace", "problem": None}):
            with self.subTest(issue=issue):
                with self.assertRaisesRegex(ValueError, "problem"):
                    grade(key, {"issues": [issue]})

        issue = {"where": " Pace ", "problem": "Recorded after tipoff."}
        result = grade(key, {"issues": [issue]})
        self.assertTrue(result["passed"])
        self.assertEqual(result["to_review"][0]["agent_said"], issue["problem"])

    def test_second_issue_cannot_overwrite_the_first(self):
        key = {"exam_id": "sample", "format": "field",
               "faults": [{"fault": "late", "target": "pace"}]}
        issues = [{"where": "pace", "problem": "Missing values."},
                  {"where": " Pace ", "problem": "Recorded after tipoff."}]
        with self.assertRaisesRegex(ValueError, "pace"):
            grade(key, {"issues": issues})

    def test_valid_submissions_still_score_misses_and_false_alarms(self):
        fault = {"fault": "late", "target": "pace"}
        key = {"exam_id": "sample", "faults": [fault]}
        self.assertTrue(grade(key, {"findings": [fault]})["passed"])
        self.assertEqual(grade(key, {"findings": []})["missed"], [fault])
        clean = {"exam_id": "sample", "faults": []}
        self.assertEqual(grade(clean, {"findings": [fault]})["false_alarms"], [fault])

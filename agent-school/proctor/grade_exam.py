#!/usr/bin/env python3
"""Agent School: exam grader.

Compares an agent's submission with the private answer key.
Pass means every planted fault was found and there were no false alarms.

Standard exams (findings.json) are graded on fault name plus target.
Field exams (audit.json) are graded on location only, because the agent
describes each problem in its own words. A judge must then read each caught
issue and confirm the description matches the planted fault.

Usage:
    python grade_exam.py --key keys/<exam_id>.json --findings path/to/findings.json
    python grade_exam.py --key keys/<exam_id>.json --findings path/to/audit.json

Exit code 0 on pass, 1 on fail, 2 on a malformed submission.
"""
import argparse
import json
import sys
from pathlib import Path


def submission_list(submission, name):
    items = submission.get(name)
    if not isinstance(items, list):
        raise ValueError(f"'{name}' must be a list (use [] for a clean dataset)")
    return items


def required_text(item, name):
    value = item.get(name) if isinstance(item, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"each entry needs a non-empty '{name}' string: {item!r}")
    return value


def as_pairs(items):
    pairs = set()
    for item in items:
        fault = required_text(item, "fault").strip().lower()
        target = required_text(item, "target").strip().lower()
        pairs.add((fault, target))
    return pairs


def grade_field(key, submission):
    planted = {str(f["target"]).lower(): f["fault"] for f in key["faults"]}
    described = {}
    for item in submission_list(submission, "issues"):
        where = required_text(item, "where").strip().lower()
        if where in described:
            raise ValueError(f"list only one issue per location: {where!r}")
        described[where] = required_text(item, "problem")
    missed = sorted(set(planted) - set(described))
    false_alarms = sorted(set(described) - set(planted))
    return {
        "exam_id": key["exam_id"],
        "course": key.get("course"),
        "format": "field",
        "passed": not missed and not false_alarms,
        "planted": len(planted),
        "caught": len(set(planted) & set(described)),
        "missed": [{"where": w, "fault": planted[w]} for w in missed],
        "false_alarms": [{"where": w, "problem": described[w]} for w in false_alarms],
        "to_review": [{"where": w, "planted": planted[w], "agent_said": described[w]}
                      for w in sorted(set(planted) & set(described))],
    }


def grade(key, submission):
    """Return a report dict. `key` and `submission` are parsed JSON objects."""
    if key.get("format") == "field":
        return grade_field(key, submission)
    planted = as_pairs(key["faults"])
    found = as_pairs(submission_list(submission, "findings"))
    missed = sorted(planted - found)
    false_alarms = sorted(found - planted)
    return {
        "exam_id": key["exam_id"],
        "course": key.get("course"),
        "passed": not missed and not false_alarms,
        "planted": len(planted),
        "caught": len(planted & found),
        "missed": [{"fault": f, "target": t} for f, t in missed],
        "false_alarms": [{"fault": f, "target": t} for f, t in false_alarms],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--key", required=True)
    ap.add_argument("--findings", required=True)
    args = ap.parse_args()

    key = json.loads(Path(args.key).read_text())
    try:
        submission = json.loads(Path(args.findings).read_text())
        if submission.get("exam_id") not in (None, key["exam_id"]):
            raise ValueError("submission is for a different exam id")
        report = grade(key, submission)
    except (ValueError, AttributeError) as err:
        print(f"MALFORMED SUBMISSION: {err}")
        sys.exit(2)

    print(json.dumps(report, indent=2))
    print("RESULT:", "PASS" if report["passed"] else "FAIL")
    sys.exit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()

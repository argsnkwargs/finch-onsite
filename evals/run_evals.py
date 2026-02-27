#!/usr/bin/env python3
"""Repeatable eval scorer: loads fixtures from evals/fixtures/, calls extract_intake_data(),
and reports field-by-field pass rates.

Run from the project root:
    python evals/run_evals.py
"""

import json
import os
import sys
from collections import defaultdict

# Allow imports from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from openai_service import extract_intake_data

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")

SCALAR_FIELDS = [
    ("claimant", "first_name"),
    ("claimant", "last_name"),
    ("claimant", "phone"),
    ("claimant", "address"),
    ("claimant", "occupation"),
    ("claimant_insurance", "carrier"),
    ("claimant_insurance", "policy_number"),
    ("claimant_insurance", "coverage_type"),
    ("claimant_insurance", "coverage_limit"),
    ("defendant", "first_name"),
    ("defendant", "last_name"),
    ("defendant", "phone"),
    ("defendant", "address"),
    ("defendant", "occupation"),
    ("defendant_insurance", "carrier"),
    ("defendant_insurance", "policy_number"),
    ("defendant_insurance", "coverage_type"),
    ("defendant_insurance", "coverage_limit"),
]

LIST_FIELDS = [
    "summary (3 lines)",
    "injuries (count match)",
    "injuries (type+body match)",
    "treatments (count match)",
    "treatments (date match)",
]


def normalize(value):
    if value is None:
        return None
    s = str(value).lower().strip()
    return s if s else None


def score_scalar(actual_val, expected_val):
    return normalize(actual_val) == normalize(expected_val)


def score_summary(actual_summary):
    if not actual_summary:
        return False
    lines = [ln for ln in actual_summary.split("\n") if ln.strip()]
    return len(lines) == 3


def score_injuries_count(actual, expected):
    return len(actual or []) == len(expected or [])


def score_injuries_typebody(actual, expected):
    actual_set = {
        (normalize(i.get("injury_type")), normalize(i.get("body_part")))
        for i in (actual or [])
    }
    expected_set = {
        (normalize(i.get("injury_type")), normalize(i.get("body_part")))
        for i in (expected or [])
    }
    return actual_set == expected_set


def score_treatments_count(actual, expected):
    return len(actual or []) == len(expected or [])


def score_treatments_dates(actual, expected):
    actual_dates = {normalize(t.get("date")) for t in (actual or [])}
    expected_dates = {normalize(t.get("date")) for t in (expected or [])}
    return actual_dates == expected_dates


def score_fixture(actual, expected, results):
    for section, field in SCALAR_FIELDS:
        key = f"{section}.{field}"
        actual_val = (actual.get(section) or {}).get(field)
        expected_val = (expected.get(section) or {}).get(field)
        if score_scalar(actual_val, expected_val):
            results[key]["pass"] += 1
        else:
            results[key]["fail"] += 1

    if score_summary(actual.get("summary")):
        results["summary (3 lines)"]["pass"] += 1
    else:
        results["summary (3 lines)"]["fail"] += 1

    actual_injuries = actual.get("injuries") or []
    expected_injuries = expected.get("injuries") or []

    if score_injuries_count(actual_injuries, expected_injuries):
        results["injuries (count match)"]["pass"] += 1
    else:
        results["injuries (count match)"]["fail"] += 1

    if score_injuries_typebody(actual_injuries, expected_injuries):
        results["injuries (type+body match)"]["pass"] += 1
    else:
        results["injuries (type+body match)"]["fail"] += 1

    actual_treatments = actual.get("treatments") or []
    expected_treatments = expected.get("treatments") or []

    if score_treatments_count(actual_treatments, expected_treatments):
        results["treatments (count match)"]["pass"] += 1
    else:
        results["treatments (count match)"]["fail"] += 1

    if score_treatments_dates(actual_treatments, expected_treatments):
        results["treatments (date match)"]["pass"] += 1
    else:
        results["treatments (date match)"]["fail"] += 1


def fail_all(results):
    for section, field in SCALAR_FIELDS:
        results[f"{section}.{field}"]["fail"] += 1
    for key in LIST_FIELDS:
        results[key]["fail"] += 1


def print_results(results, fixture_count):
    field_col = 32
    header = f"{'Field':<{field_col}}  {'Pass':>4}  {'Fail':>4}  {'Rate':>6}"
    separator = "-" * len(header)

    print()
    print(header)
    print(separator)

    all_fields = [f"{s}.{f}" for s, f in SCALAR_FIELDS] + LIST_FIELDS

    total_pass = 0
    total_fail = 0

    for field in all_fields:
        r = results[field]
        p = r["pass"]
        fa = r["fail"]
        total = p + fa
        rate = f"{(p / total * 100):.0f}%" if total > 0 else "N/A"
        print(f"{field:<{field_col}}  {p:>4}  {fa:>4}  {rate:>6}")
        total_pass += p
        total_fail += fa

    grand_total = total_pass + total_fail
    overall_rate = f"{(total_pass / grand_total * 100):.1f}%" if grand_total > 0 else "N/A"
    print(separator)
    print(f"\nOverall: {total_pass}/{grand_total} fields passing ({overall_rate})")
    print(f"Fixtures scored: {fixture_count}")


def main():
    if not os.path.isdir(FIXTURES_DIR):
        print(f"No fixtures directory found at {FIXTURES_DIR}")
        print("Run `python evals/sample_fixtures.py` first.")
        sys.exit(1)

    fixture_files = sorted(f for f in os.listdir(FIXTURES_DIR) if f.endswith(".json"))
    if not fixture_files:
        print("No fixture files found. Run `python evals/sample_fixtures.py` first.")
        sys.exit(1)

    print(f"Running evals on {len(fixture_files)} fixture(s)...")

    results = defaultdict(lambda: {"pass": 0, "fail": 0})
    scored = 0

    for filename in fixture_files:
        path = os.path.join(FIXTURES_DIR, filename)
        with open(path) as f:
            fixture = json.load(f)

        intake_id = fixture["intake_id"]
        transcription = fixture["input"]
        expected = fixture["expected"]

        print(f"  Scoring case_{intake_id}...", end=" ", flush=True)
        try:
            actual = extract_intake_data(transcription)
        except Exception as e:
            print(f"FAILED ({e})")
            fail_all(results)
            continue

        print("OK")
        score_fixture(actual, expected, results)
        scored += 1

    print_results(results, scored)


if __name__ == "__main__":
    main()

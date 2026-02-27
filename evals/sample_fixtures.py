#!/usr/bin/env python3
"""One-time script: samples up to 10 random intakes from the DB, calls extract_intake_data()
on each, and writes the result as a fixture JSON to evals/fixtures/case_<id>.json.

Run from the project root:
    python evals/sample_fixtures.py
"""

import json
import os
import random
import sys

# Allow imports from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database import SessionLocal, init_db
from models import Intake
from openai_service import extract_intake_data

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")
SAMPLE_SIZE = 3


def main():
    init_db()
    os.makedirs(FIXTURES_DIR, exist_ok=True)

    db = SessionLocal()
    try:
        intakes = db.query(Intake).all()
    finally:
        db.close()

    if not intakes:
        print("No intakes found in DB. Add some intakes first.")
        sys.exit(1)

    random.shuffle(intakes)
    sample = intakes[:SAMPLE_SIZE]

    print(f"Sampling {len(sample)} intake(s) from {len(intakes)} total...")

    written = 0
    for intake in sample:
        transcription = intake.formatted_transcription or intake.raw_transcription
        print(f"  Extracting intake {intake.id}...", end=" ", flush=True)
        try:
            expected = extract_intake_data(transcription)
        except Exception as e:
            print(f"FAILED ({e})")
            continue

        fixture = {
            "intake_id": intake.id,
            "input": transcription,
            "expected": expected,
        }

        path = os.path.join(FIXTURES_DIR, f"case_{intake.id}.json")
        with open(path, "w") as f:
            json.dump(fixture, f, indent=2)
        print(f"OK -> {path}")
        written += 1

    print(f"\nDone. {written} fixture(s) written to {FIXTURES_DIR}/")


if __name__ == "__main__":
    main()

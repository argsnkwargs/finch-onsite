#!/usr/bin/env python3
"""Create sample intakes for testing the transcription script."""

import json
from database import SessionLocal, init_db
from models import Intake

init_db()
db = SessionLocal()

try:
    # Sample 1: JSON array format
    sample1 = json.dumps([
        {"speaker": "John Doe", "text": "I was hit by a car at 5th and Main."},
        {"speaker": "Officer", "text": "Were you injured?"},
        {"speaker": "John Doe", "text": "Yes, my left arm is in pain."}
    ])

    # Sample 2: Concatenated JSON objects
    sample2 = '{"speaker": "Jane Smith", "text": "I slipped on wet floor at the store."}\n{"speaker": "Manager", "text": "When did this happen?"}\n{"speaker": "Jane Smith", "text": "About an hour ago."}'

    # Sample 3: Plain text
    sample3 = "Client called in to report a workplace injury. Hit head on cabinet door."

    intakes = [
        Intake(raw_transcription=sample1),
        Intake(raw_transcription=sample2),
        Intake(raw_transcription=sample3),
    ]

    db.add_all(intakes)
    db.commit()

    print(f"✓ Created {len(intakes)} sample intake(s)")

finally:
    db.close()

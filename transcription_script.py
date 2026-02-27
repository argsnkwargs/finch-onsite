#!/usr/bin/env python3
"""
Script to format all transcriptions in the database.
Queries all intakes and generates formatted_transcription for each.
"""

import logging
from database import SessionLocal, init_db
from models import Intake
from transcription_service import format_transcription

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


def format_all_transcriptions():
    """Query all intakes and format their transcriptions."""
    init_db()
    db = SessionLocal()

    try:
        intakes = db.query(Intake).all()

        if not intakes:
            logger.info("No intakes found in database.")
            return

        logger.info(f"Found {len(intakes)} intake(s). Processing...")
        updated_count = 0

        for intake in intakes:
            if not intake.raw_transcription:
                logger.warning(f"Intake #{intake.id}: Skipping (no raw transcription)")
                continue

            formatted = format_transcription(intake.raw_transcription)
            intake.formatted_transcription = formatted
            updated_count += 1
            logger.info(f"Intake #{intake.id}: Reformatted transcription")

        db.commit()
        logger.info(f"\n✓ Complete! Updated {updated_count} intake(s).")

    except Exception as e:
        logger.error(f"Error: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    format_all_transcriptions()

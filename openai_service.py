import os
import logging
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def extract_intake_data(transcription: str) -> dict:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "user", "content": transcription},
        ],
    )
    logger.info("OpenAI response: %s", response)
    return {
        "claimant_name": None,
        "claimant_phone": None,
        "claimant_email": None,
        "incident_date": None,
        "incident_location": None,
        "incident_description": None,
        "injuries": None,
        "medical_treatment": None,
        "insurance_info": None,
        "at_fault_party": None,
    }

import os
from dotenv import load_dotenv

load_dotenv()


def extract_intake_data(transcription: str) -> dict:
    """
    Extract structured fields from a raw intake transcription using OpenAI.

    Stub implementation — returns None for all fields.
    Replace with real OpenAI call once prompt + schema are finalized.
    """
    # TODO: Replace stub with actual OpenAI call
    # api_key = os.getenv("OPENAI_API_KEY")
    # client = openai.OpenAI(api_key=api_key)
    # response = client.chat.completions.create(...)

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

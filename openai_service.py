import os
import json
import logging
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SYSTEM_PROMPT = """
You are a legal intake data extraction assistant for a personal injury law firm.

Given a raw intake transcription, extract structured information and return it as a JSON object with the following shape. Use null for any field that cannot be determined from the transcription.

{
  "claimant": {
    "first_name": string | null,
    "last_name": string | null,
    "phone": string | null,
    "address": string | null,
    "occupation": string | null
  },
  "claimant_insurance": {
    "carrier": string | null,
    "policy_number": string | null,
    "coverage_type": string | null,
    "coverage_limit": string | null
  },
  "defendant": {
    "first_name": string | null,
    "last_name": string | null,
    "phone": string | null,
    "address": string | null,
    "occupation": string | null
  },
  "defendant_insurance": {
    "carrier": string | null,
    "policy_number": string | null,
    "coverage_type": string | null,
    "coverage_limit": string | null
  },
}

Rules:
- The claimant is the injured party filing the claim.
- The defendant is the at-fault party.
- Extract phone numbers in the format they appear in the transcription.
- Extract addresses as a single string.
- Return only the JSON object with no additional commentary.
""".strip()


def extract_intake_data(transcription: str) -> dict:
    logger.info("Sending transcription to OpenAI:\n%s", transcription)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": transcription},
        ],
    )
    logger.info("OpenAI raw response: %s", response)

    content = response.choices[0].message.content
    extracted = json.loads(content)
    logger.info("OpenAI extracted data: %s", json.dumps(extracted, indent=2))

    return extracted

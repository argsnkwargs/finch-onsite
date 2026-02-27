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
  "summary": [string, string, string] | null,  // array of exactly 3 strings: [incident, fault, consequences]
  "claimant": {
    "first_name": string | null,
    "last_name": string | null,
    "phone": string | null,
    "address": string | null,
    "occupation": string | null,
    "citation": string | null
  },
  "claimant_insurance": {
    "carrier": string | null,
    "policy_number": string | null,
    "coverage_type": string | null,
    "coverage_limit": string | null,
    "citation": string | null
  },
  "defendant": {
    "first_name": string | null,
    "last_name": string | null,
    "phone": string | null,
    "address": string | null,
    "occupation": string | null,
    "citation": string | null
  },
  "defendant_insurance": {
    "carrier": string | null,
    "policy_number": string | null,
    "coverage_type": string | null,
    "coverage_limit": string | null,
    "citation": string | null
  },
  "injuries": [
    {
      "severity": string | null,
      "injury_type": string | null,
      "body_part": string | null,
      "citation": string | null
    }
  ],
  "treatments": [
    {
      "procedures_performed": string | null,
      "date": string (ISO 8601 format) | null,
      "provider_address": string | null,
      "provider_phone": string | null,
      "provider_entity_name": string | null,
      "doctor_name": string | null,
      "citation": string | null
    }
  ]
}

Rules:
- The claimant is the injured party filing the claim.
- The defendant is the at-fault party.
- For the summary: return an array of exactly 3 strings (never a plain string):
  Index 0: How the incident happened (the incident description)
  Index 1: Who is at fault (clearly state the defendant's name or role and why they are at fault)
  Index 2: Key consequences or injuries resulting from the incident
  Be concise and factual.
- Extract phone numbers in the format they appear in the transcription.
- Extract addresses as a single string.
- For injuries, extract all distinct injuries mentioned. Severity should be descriptive (e.g., "severe", "moderate", "mild") or null if not specified.
- For treatments, extract all procedures and medical interventions mentioned. Include provider details and dates when available. Format dates as ISO 8601 (YYYY-MM-DD).
- For each entity's "citation" field: quote the verbatim line(s) from the transcript that most directly support that entity's extracted fields. Include the speaker name exactly as it appears (e.g. "Attorney: What is your name?\nClient: My name is John Smith."). Join multiple lines with \n. Use null if no supporting quote exists.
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

    # Normalize summary: model returns an array of 3 strings; join to \n-delimited string
    if isinstance(extracted.get("summary"), list):
        extracted["summary"] = "\n".join(str(s) for s in extracted["summary"])

    logger.info("OpenAI extracted data: %s", json.dumps(extracted, indent=2))

    return extracted

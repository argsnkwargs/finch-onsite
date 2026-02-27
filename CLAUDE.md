# Finch — Personal Injury Intake App

## What this is
A web app for a personal injury law firm. It accepts bulk intake transcriptions, stores them, uses OpenAI to extract structured fields, and persists party/insurance data to the database.

## Stack
- **Backend**: Flask + Jinja2 (server-rendered HTML)
- **Database**: SQLite via SQLAlchemy (`intakes.db`)
- **AI**: OpenAI Python SDK (`gpt-4o-mini`, JSON mode)
- **Config**: python-dotenv

## Project structure
```
app.py               # Flask app, all routes
models.py            # Party, InsurancePolicy, Intake, Injury, Treatment SQLAlchemy models
database.py          # SQLite engine, SessionLocal, init_db()
openai_service.py    # extract_intake_data() — real OpenAI call, returns structured dict
transcription_service.py # format_transcription() — converts raw JSON to {Speaker}: {Text} format
templates/
  base.html          # Layout shell (nav: "Upload Intakes" button + flash messages)
  index.html         # List all intakes (View + Process buttons per row)
  new_intake.html    # Form to paste single transcription (not linked in nav)
  intake_detail.html # Case Summary + Intake, Claimant, Defendant, Insurance, Injuries, Treatments, Formatted Transcription
  upload_intakes.html # Bulk upload form (file or paste)
static/style.css     # Minimal styling
requirements.txt
.env.example
setup.sh             # Creates venv and installs deps
```

## Routes
| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | List all intakes (View + Process buttons per row) |
| GET | `/intakes/new` | Form to paste single raw transcription |
| POST | `/intakes` | Save single intake, redirect to detail |
| GET | `/intakes/<id>` | View intake detail — cards for summary, intake, parties, insurance, injuries, treatments, formatted transcription |
| POST | `/intakes/<id>/process` | Extract via OpenAI, wipe + repersist party/insurance/summary, redirect to detail |
| POST | `/intakes/<id>/status` | Update intake status (pending/approved/rejected), redirect to detail |
| GET | `/intakes/upload` | Bulk upload form |
| POST | `/intakes/upload` | Parse concatenated JSON objects, save each as an Intake row |

## Bulk upload
- Accepts a file upload or pasted text containing concatenated JSON objects: `{...}{...}...`
- Parsed with `parse_concatenated_json()` in `app.py` using `json.JSONDecoder.raw_decode()`
- Each object is serialized as a JSON string and stored as `raw_transcription`
- No extraction triggered on upload; redirects to index with a flash count

## Transcription formatting
- `transcription_service.format_transcription(raw)` converts raw JSON transcriptions to readable {Speaker}: {Text} format
- Handles JSON arrays and concatenated JSON objects
- Supports common field names: `speaker`/`Speaker`, `text`/`Text`, `message`/`Message`, etc.
- Stores formatted version in `formatted_transcription` field on intake creation/upload
- Falls back to raw text if JSON parsing fails
- Displayed first on intake detail page for easy reading

## OpenAI integration
- `openai_service.extract_intake_data(transcription)` sends transcription to `gpt-4o-mini` with JSON mode
- System prompt instructs extraction of summary, claimant, defendant, claimant_insurance, defendant_insurance, injuries, treatments
- Summary: 3-line case overview (Line 1: incident description, Line 2: who is at fault with reason, Line 3: key consequences)
- Logs the transcription before sending, and logs raw + parsed response
- Returns dict with keys: `summary`, `claimant`, `claimant_insurance`, `defendant`, `defendant_insurance`, `injuries[]`, `treatments[]`
- Intake `status` is NOT extracted by OpenAI — set manually by lawyers via dropdown

## Process flow (`POST /intakes/<id>/process`)
1. Call OpenAI to extract structured data (summary, parties, insurance, injuries, treatments)
2. Store extracted summary on the intake
3. Delete existing insurance policies, Party records, Injuries, and Treatments linked to the intake
4. Null out `claimant_id` / `defendant_id` on the intake and flush
5. Create new `Party` + `InsurancePolicy` rows for claimant and defendant
6. Create new `Injury` rows for each extracted injury
7. Create new `Treatment` rows for each extracted treatment (parse date from ISO 8601)
8. Update `intake.claimant_id` and `intake.defendant_id`, commit

## Data model

**`parties`**
- `id` — integer PK
- `first_name`, `last_name`, `phone`, `address`, `occupation` — varchar

**`insurance_policies`**
- `id` — integer PK
- `carrier`, `policy_number`, `coverage_type`, `coverage_limit` — varchar
- `party_id` — FK → `parties.id`

**`intakes`**
- `id` — integer PK
- `raw_transcription` — text
- `formatted_transcription` — text (formatted as {Speaker}: {Text} per line)
- `summary` — text (3-line case summary: incident, fault, consequences)
- `status` — varchar, default `pending` (`pending` | `approved` | `rejected`), set by lawyers via dropdown
- `created_at` — datetime
- `claimant_id` — FK → `parties.id`
- `defendant_id` — FK → `parties.id`

**`injuries`**
- `id` — integer PK
- `severity`, `injury_type`, `body_part` — varchar
- `intake_id` — FK → `intakes.id`

**`treatments`**
- `id` — integer PK
- `procedures_performed` — text
- `date` — datetime
- `provider_address`, `provider_phone`, `provider_entity_name`, `doctor_name` — varchar
- `intake_id` — FK → `intakes.id`

## Eval harness (`evals/`)

```
evals/
  sample_fixtures.py   # One-time: samples up to 3 intakes from DB → writes fixture JSONs
  run_evals.py         # Repeatable scorer: loads fixtures, calls OpenAI, reports pass rates
  fixtures/            # Auto-created; one case_<id>.json per sampled intake
```

**Fixture format** (`evals/fixtures/case_<id>.json`):
- `input` — formatted_transcription (or raw fallback)
- `expected` — what the current prompt returned at sample time; edit manually to correct ground truth

**Scoring (23 dimensions per fixture):**

| Type | Fields | Rule |
|---|---|---|
| Scalar strings | claimant/defendant × {first_name, last_name, phone, address, occupation} + both `*_insurance` × {carrier, policy_number, coverage_type, coverage_limit} = **18 fields** | Normalize (lowercase+strip) → exact match; both null = pass |
| Summary | `summary` | Pass if actual has exactly **3 non-empty lines** |
| Injuries | `injuries` | **Count match** + **`(injury_type, body_part)` set match** |
| Treatments | `treatments` | **Count match** + **date set match** (ISO string) |

**Workflow:**
```bash
python evals/sample_fixtures.py   # bootstrap fixtures (one-time per set)
python evals/run_evals.py         # score current prompt against fixtures
# edit fixtures/case_*.json to correct wrong `expected` values → re-run
```

## Running locally
```bash
./setup.sh
source .venv/bin/activate
cp .env.example .env  # add OPENAI_API_KEY
python app.py
```
App runs on **http://localhost:5001** (port 5000 conflicts with macOS AirPlay Receiver).

## Environment
```
OPENAI_API_KEY=...
```

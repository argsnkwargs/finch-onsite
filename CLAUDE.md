# Finch — Personal Injury Intake App

## What this is
A demo web app for a personal injury law firm. It accepts raw intake transcriptions, stores them in a database, and will use OpenAI to extract structured fields from each one.

## Stack
- **Backend**: Flask + Jinja2 (server-rendered HTML)
- **Database**: SQLite via SQLAlchemy (`intakes.db`)
- **AI**: OpenAI Python SDK (extraction is stubbed — real prompt TBD)
- **Config**: python-dotenv

## Project structure
```
app.py               # Flask app, all routes
models.py            # Party, InsurancePolicy, Intake SQLAlchemy models
database.py          # SQLite engine, SessionLocal, init_db()
openai_service.py    # extract_intake_data() — real OpenAI call, logs response, returns None for all fields
templates/
  base.html          # Layout shell (nav: "Upload Intakes" button + flash messages)
  index.html         # List all intakes (View + Process buttons per row)
  new_intake.html    # Form to paste single transcription (not linked in nav)
  intake_detail.html # 5 cards: Intake, Claimant, Defendant, Insurance, Raw Transcription
  upload_intakes.html # Bulk upload form (file or paste)
static/style.css     # Minimal styling
requirements.txt
.env.example
setup.sh             # Creates venv and installs deps
```

## Routes
| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | List all intakes (with View + Process buttons per row) |
| GET | `/intakes/new` | Form to paste single raw transcription |
| POST | `/intakes` | Save single intake, redirect to detail |
| GET | `/intakes/<id>` | View raw transcription only (no OpenAI call) |
| POST | `/intakes/<id>/process` | Send raw transcription to OpenAI, log response, redirect to index |
| GET | `/intakes/upload` | Bulk upload form |
| POST | `/intakes/upload` | Parse concatenated JSON objects, save each as an Intake row |

## Bulk upload
- Accepts a file upload or pasted text containing concatenated JSON objects: `{...}{...}...`
- Parsed with `parse_concatenated_json()` in `app.py` using `json.JSONDecoder.raw_decode()`
- Each object is serialized back to a JSON string and stored as `raw_transcription`
- No extraction is triggered on upload; redirects to index with a flash count

## OpenAI integration
- `openai_service.py` makes a real `gpt-4o-mini` call with the raw transcription as the user message
- Response is logged via `logger.info` — nothing is stored or returned yet
- Only triggered explicitly via `POST /intakes/<id>/process` ("Process" button on index)
- "View" does NOT call OpenAI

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
- `status` — varchar, default `pending` (`pending` | `approved` | `rejected`)
- `created_at` — datetime
- `claimant_id` — FK → `parties.id`
- `defendant_id` — FK → `parties.id`

## Running locally
```bash
./setup.sh
source .venv/bin/activate
cp .env.example .env  # add OPENAI_API_KEY when ready
python app.py
```
App runs on **http://localhost:5001** (port 5000 conflicts with macOS AirPlay Receiver).

## OpenAI extraction (prompt TBD)
`openai_service.extract_intake_data()` makes a real API call but the prompt is a placeholder (raw transcription sent as-is). Structured fields are not yet parsed from the response — all return `None`. Real prompt + schema to be defined.

## Environment
```
OPENAI_API_KEY=...
```

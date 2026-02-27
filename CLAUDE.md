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
models.py            # Intake SQLAlchemy model
database.py          # SQLite engine, SessionLocal, init_db()
openai_service.py    # extract_intake_data() — stubbed, returns None for all fields
templates/
  base.html          # Layout shell (nav: "Upload Intakes" button + flash messages)
  index.html         # List all intakes
  new_intake.html    # Form to paste single transcription (not linked in nav)
  intake_detail.html # View one intake + structured fields
  upload_intakes.html # Bulk upload form (file or paste)
static/style.css     # Minimal styling
requirements.txt
.env.example
setup.sh             # Creates venv and installs deps
```

## Routes
| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | List all intakes |
| GET | `/intakes/new` | Form to paste single raw transcription |
| POST | `/intakes` | Save single intake, redirect to detail |
| GET | `/intakes/<id>` | View intake + OpenAI-extracted fields |
| GET | `/intakes/upload` | Bulk upload form |
| POST | `/intakes/upload` | Parse concatenated JSON objects, save each as an Intake row |

## Bulk upload
- Accepts a file upload or pasted text containing concatenated JSON objects: `{...}{...}...`
- Parsed with `parse_concatenated_json()` in `app.py` using `json.JSONDecoder.raw_decode()`
- Each object is serialized back to a JSON string and stored as `raw_transcription`
- No extraction is triggered on upload; redirects to index with a flash count

## Data model
**`intakes` table**
- `id` — integer PK
- `raw_transcription` — text (pasted intake transcript)
- `created_at` — datetime

Structured fields are NOT stored — extracted on-the-fly by `openai_service.extract_intake_data()` on each detail page load.

## Running locally
```bash
./setup.sh
source .venv/bin/activate
cp .env.example .env  # add OPENAI_API_KEY when ready
python app.py
```
App runs on **http://localhost:5001** (port 5000 conflicts with macOS AirPlay Receiver).

## OpenAI extraction (stub)
`openai_service.py` returns a dict with `None` for all fields:
`claimant_name`, `claimant_phone`, `claimant_email`, `incident_date`,
`incident_location`, `incident_description`, `injuries`, `medical_treatment`,
`insurance_info`, `at_fault_party`

Real prompt + schema to be defined. Wire up in `extract_intake_data()`.

## Environment
```
OPENAI_API_KEY=...
```

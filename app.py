import json
from flask import Flask, render_template, request, redirect, url_for, flash
from database import SessionLocal, init_db
from models import Intake, Party, InsurancePolicy
from openai_service import extract_intake_data


def parse_concatenated_json(text):
    decoder = json.JSONDecoder()
    idx = 0
    objects = []
    while idx < len(text):
        while idx < len(text) and text[idx].isspace():
            idx += 1
        if idx >= len(text):
            break
        obj, end = decoder.raw_decode(text, idx)
        objects.append(obj)
        idx = end
    return objects

app = Flask(__name__)
app.secret_key = "finch-dev-secret"


@app.route("/")
def index():
    db = SessionLocal()
    try:
        intakes = db.query(Intake).order_by(Intake.created_at.desc()).all()
    finally:
        db.close()
    return render_template("index.html", intakes=intakes)


@app.route("/intakes/new")
def new_intake():
    return render_template("new_intake.html")


@app.route("/intakes", methods=["POST"])
def create_intake():
    raw_transcription = request.form.get("raw_transcription", "").strip()
    if not raw_transcription:
        return render_template("new_intake.html", error="Transcription cannot be empty.")

    db = SessionLocal()
    try:
        intake = Intake(raw_transcription=raw_transcription)
        db.add(intake)
        db.commit()
        db.refresh(intake)
        intake_id = intake.id
    finally:
        db.close()

    return redirect(url_for("intake_detail", intake_id=intake_id))


@app.route("/intakes/<int:intake_id>")
def intake_detail(intake_id):
    db = SessionLocal()
    try:
        intake = db.get(Intake, intake_id)
        if intake is None:
            return render_template("404.html"), 404

        claimant = intake.claimant
        defendant = intake.defendant
        claimant_policies = claimant.insurance_policies if claimant else []
        defendant_policies = defendant.insurance_policies if defendant else []
    finally:
        db.close()

    return render_template(
        "intake_detail.html",
        intake=intake,
        claimant=claimant,
        defendant=defendant,
        claimant_policies=claimant_policies,
        defendant_policies=defendant_policies,
    )


@app.route("/intakes/<int:intake_id>/process", methods=["POST"])
def process_intake(intake_id):
    db = SessionLocal()
    try:
        intake = db.get(Intake, intake_id)
        if intake is None:
            return render_template("404.html"), 404

        extracted = extract_intake_data(intake.raw_transcription)

        # Wipe existing party + insurance data linked to this intake
        for party_id in [intake.claimant_id, intake.defendant_id]:
            if party_id:
                db.query(InsurancePolicy).filter_by(party_id=party_id).delete()
                db.query(Party).filter_by(id=party_id).delete()
        intake.claimant_id = None
        intake.defendant_id = None
        db.flush()

        # Persist claimant
        claimant_data = extracted.get("claimant") or {}
        claimant = Party(**{k: claimant_data.get(k) for k in ("first_name", "last_name", "phone", "address", "occupation")})
        db.add(claimant)
        db.flush()
        intake.claimant_id = claimant.id

        claimant_ins_data = extracted.get("claimant_insurance") or {}
        db.add(InsurancePolicy(party_id=claimant.id, **{k: claimant_ins_data.get(k) for k in ("carrier", "policy_number", "coverage_type", "coverage_limit")}))

        # Persist defendant
        defendant_data = extracted.get("defendant") or {}
        defendant = Party(**{k: defendant_data.get(k) for k in ("first_name", "last_name", "phone", "address", "occupation")})
        db.add(defendant)
        db.flush()
        intake.defendant_id = defendant.id

        defendant_ins_data = extracted.get("defendant_insurance") or {}
        db.add(InsurancePolicy(party_id=defendant.id, **{k: defendant_ins_data.get(k) for k in ("carrier", "policy_number", "coverage_type", "coverage_limit")}))

        db.add(intake)
        db.commit()
    finally:
        db.close()

    flash(f"Intake #{intake_id} processed and saved.")
    return redirect(url_for("intake_detail", intake_id=intake_id))


@app.route("/intakes/upload", methods=["GET"])
def upload_intakes_form():
    return render_template("upload_intakes.html")


@app.route("/intakes/upload", methods=["POST"])
def upload_intakes():
    raw_text = None

    uploaded_file = request.files.get("json_file")
    if uploaded_file and uploaded_file.filename:
        raw_text = uploaded_file.read().decode("utf-8")
    else:
        raw_text = request.form.get("json_text", "").strip()

    if not raw_text:
        return render_template("upload_intakes.html", error="No JSON provided.")

    try:
        objects = parse_concatenated_json(raw_text)
    except json.JSONDecodeError as e:
        return render_template("upload_intakes.html", error=f"Invalid JSON: {e}")

    if not objects:
        return render_template("upload_intakes.html", error="No objects found in input.")

    db = SessionLocal()
    try:
        for obj in objects:
            intake = Intake(raw_transcription=json.dumps(obj))
            db.add(intake)
        db.commit()
    finally:
        db.close()

    flash(f"{len(objects)} transcription(s) uploaded successfully.")
    return redirect(url_for("index"))


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    init_db()
    app.run(debug=True, port=5001)

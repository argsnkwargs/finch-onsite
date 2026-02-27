import json
from flask import Flask, render_template, request, redirect, url_for, flash
from sqlalchemy.orm import joinedload
from datetime import datetime
from database import SessionLocal, init_db
from models import Intake, Party, InsurancePolicy, Injury, Treatment
from openai_service import extract_intake_data
from transcription_service import format_transcription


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
        formatted = format_transcription(raw_transcription)
        intake = Intake(raw_transcription=raw_transcription, formatted_transcription=formatted)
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
        intake = db.query(Intake).options(
            joinedload(Intake.injuries),
            joinedload(Intake.treatments)
        ).filter(Intake.id == intake_id).first()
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


@app.route("/intakes/<int:intake_id>/status", methods=["POST"])
def update_intake_status(intake_id):
    status = request.form.get("status", "").strip()
    if status not in ["pending", "approved", "rejected"]:
        flash("Invalid status.", "error")
        return redirect(url_for("intake_detail", intake_id=intake_id))

    db = SessionLocal()
    try:
        intake = db.get(Intake, intake_id)
        if intake is None:
            return render_template("404.html"), 404
        intake.status = status
        db.commit()
        flash(f"Intake #{intake_id} marked as {status}.")
    finally:
        db.close()

    return redirect(url_for("intake_detail", intake_id=intake_id))


@app.route("/intakes/<int:intake_id>/process", methods=["POST"])
def process_intake(intake_id):
    db = SessionLocal()
    try:
        intake = db.get(Intake, intake_id)
        if intake is None:
            return render_template("404.html"), 404

        extracted = extract_intake_data(intake.formatted_transcription or intake.raw_transcription)

        # Store summary
        intake.summary = extracted.get("summary")

        # Wipe existing party + insurance + injuries + treatments data linked to this intake
        for party_id in [intake.claimant_id, intake.defendant_id]:
            if party_id:
                db.query(InsurancePolicy).filter_by(party_id=party_id).delete()
                db.query(Party).filter_by(id=party_id).delete()
        db.query(Injury).filter_by(intake_id=intake_id).delete()
        db.query(Treatment).filter_by(intake_id=intake_id).delete()
        intake.claimant_id = None
        intake.defendant_id = None
        db.flush()

        # Persist claimant
        claimant_data = extracted.get("claimant") or {}
        claimant = Party(**{k: claimant_data.get(k) for k in ("first_name", "last_name", "phone", "address", "occupation")})
        claimant.citation = claimant_data.get("citation")
        db.add(claimant)
        db.flush()
        intake.claimant_id = claimant.id

        claimant_ins_data = extracted.get("claimant_insurance") or {}
        claimant_ins = InsurancePolicy(party_id=claimant.id, **{k: claimant_ins_data.get(k) for k in ("carrier", "policy_number", "coverage_type", "coverage_limit")})
        claimant_ins.citation = claimant_ins_data.get("citation")
        db.add(claimant_ins)

        # Persist defendant
        defendant_data = extracted.get("defendant") or {}
        defendant = Party(**{k: defendant_data.get(k) for k in ("first_name", "last_name", "phone", "address", "occupation")})
        defendant.citation = defendant_data.get("citation")
        db.add(defendant)
        db.flush()
        intake.defendant_id = defendant.id

        defendant_ins_data = extracted.get("defendant_insurance") or {}
        defendant_ins = InsurancePolicy(party_id=defendant.id, **{k: defendant_ins_data.get(k) for k in ("carrier", "policy_number", "coverage_type", "coverage_limit")})
        defendant_ins.citation = defendant_ins_data.get("citation")
        db.add(defendant_ins)

        # Persist injuries
        injuries_data = extracted.get("injuries") or []
        for injury_data in injuries_data:
            injury = Injury(
                severity=injury_data.get("severity"),
                injury_type=injury_data.get("injury_type"),
                body_part=injury_data.get("body_part"),
                citation=injury_data.get("citation"),
                intake_id=intake_id
            )
            db.add(injury)

        # Persist treatments
        treatments_data = extracted.get("treatments") or []
        for treatment_data in treatments_data:
            date_str = treatment_data.get("date")
            treatment_date = None
            if date_str:
                try:
                    treatment_date = datetime.fromisoformat(date_str)
                except (ValueError, TypeError):
                    treatment_date = None

            treatment = Treatment(
                procedures_performed=treatment_data.get("procedures_performed"),
                date=treatment_date,
                provider_address=treatment_data.get("provider_address"),
                provider_phone=treatment_data.get("provider_phone"),
                provider_entity_name=treatment_data.get("provider_entity_name"),
                doctor_name=treatment_data.get("doctor_name"),
                citation=treatment_data.get("citation"),
                intake_id=intake_id
            )
            db.add(treatment)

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
            raw = json.dumps(obj)
            formatted = format_transcription(raw)
            intake = Intake(raw_transcription=raw, formatted_transcription=formatted)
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

from flask import Flask, render_template, request, redirect, url_for
from database import SessionLocal, init_db
from models import Intake
from openai_service import extract_intake_data

app = Flask(__name__)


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
    finally:
        db.close()

    if intake is None:
        return render_template("404.html"), 404

    structured_data = extract_intake_data(intake.raw_transcription)
    return render_template("intake_detail.html", intake=intake, structured_data=structured_data)


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5001)

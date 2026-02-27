from datetime import datetime
from database import Base
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship


class Party(Base):
    __tablename__ = "parties"

    id = Column(Integer, primary_key=True, autoincrement=True)
    first_name = Column(String)
    last_name = Column(String)
    phone = Column(String)
    address = Column(String)
    occupation = Column(String)
    citation = Column(Text)

    insurance_policies = relationship("InsurancePolicy", back_populates="party")


class InsurancePolicy(Base):
    __tablename__ = "insurance_policies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    carrier = Column(String)
    policy_number = Column(String)
    coverage_type = Column(String)
    coverage_limit = Column(String)
    citation = Column(Text)
    party_id = Column(Integer, ForeignKey("parties.id"))

    party = relationship("Party", back_populates="insurance_policies")


class Intake(Base):
    __tablename__ = "intakes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    raw_transcription = Column(Text, nullable=False)
    formatted_transcription = Column(Text)
    summary = Column(Text)  # 3-line case summary
    status = Column(String, nullable=False, default="pending")  # pending | approved | rejected
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    claimant_id = Column(Integer, ForeignKey("parties.id"))
    defendant_id = Column(Integer, ForeignKey("parties.id"))

    claimant = relationship("Party", foreign_keys=[claimant_id])
    defendant = relationship("Party", foreign_keys=[defendant_id])
    injuries = relationship("Injury", back_populates="intake")
    treatments = relationship("Treatment", back_populates="intake")


class Injury(Base):
    __tablename__ = "injuries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    severity = Column(String)
    injury_type = Column(String)
    body_part = Column(String)
    citation = Column(Text)
    intake_id = Column(Integer, ForeignKey("intakes.id"))

    intake = relationship("Intake", back_populates="injuries")


class Treatment(Base):
    __tablename__ = "treatments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    procedures_performed = Column(Text)
    date = Column(DateTime)
    provider_address = Column(String)
    provider_phone = Column(String)
    provider_entity_name = Column(String)
    doctor_name = Column(String)
    citation = Column(Text)
    intake_id = Column(Integer, ForeignKey("intakes.id"))

    intake = relationship("Intake", back_populates="treatments")

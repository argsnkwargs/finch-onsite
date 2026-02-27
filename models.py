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

    insurance_policies = relationship("InsurancePolicy", back_populates="party")


class InsurancePolicy(Base):
    __tablename__ = "insurance_policies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    carrier = Column(String)
    policy_number = Column(String)
    coverage_type = Column(String)
    coverage_limit = Column(String)
    party_id = Column(Integer, ForeignKey("parties.id"))

    party = relationship("Party", back_populates="insurance_policies")


class Intake(Base):
    __tablename__ = "intakes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    raw_transcription = Column(Text, nullable=False)
    status = Column(String, nullable=False, default="pending")  # pending | approved | rejected
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    claimant_id = Column(Integer, ForeignKey("parties.id"))
    defendant_id = Column(Integer, ForeignKey("parties.id"))

    claimant = relationship("Party", foreign_keys=[claimant_id])
    defendant = relationship("Party", foreign_keys=[defendant_id])

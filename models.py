from datetime import datetime
from database import Base
from sqlalchemy import Column, Integer, Text, DateTime


class Intake(Base):
    __tablename__ = "intakes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    raw_transcription = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

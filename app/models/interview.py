import datetime
from sqlalchemy import Column, Integer, Text, DateTime
from app.database import Base


class Interview(Base):
    __tablename__ = "interviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    question = Column(Text)
    answer = Column(Text)
    interview_score = Column(Integer)
    feedback = Column(Text)
    strengths = Column(Text)
    improvements = Column(Text)
    interview_date = Column(DateTime, default=datetime.datetime.utcnow)
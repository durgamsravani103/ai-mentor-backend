from sqlalchemy import Column, Integer, String, Text, Float
from app.database import Base

class Onboarding(Base):
    __tablename__ = "onboarding"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, unique=True, index=True)

    full_name = Column(String)
    college = Column(String)
    degree = Column(String)
    branch = Column(String)
    year = Column(Integer)
    cgpa = Column(Float)
    skills = Column(Text)  # JSON encoded list of strings
    target_role = Column(String)
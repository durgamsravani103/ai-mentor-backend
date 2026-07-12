from sqlalchemy import Column, Integer, String, Boolean
from app.database import Base


class DailyTask(Base):
    __tablename__ = "daily_tasks"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer)

    task = Column(String)

    status = Column(Boolean, default=False)

    day = Column(Integer)
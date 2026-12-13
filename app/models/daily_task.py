
from sqlalchemy import Column, Integer, String, Boolean
from app.database import Base


class DailyTask(Base):
    __tablename__ = "daily_tasks"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, nullable=False, index=True)

    task = Column(String, nullable=False)

    status = Column(Boolean, default=False, nullable=False)

    day = Column(Integer, nullable=False)

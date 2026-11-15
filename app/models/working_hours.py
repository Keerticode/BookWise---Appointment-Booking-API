from app.db.database import Base
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, text, Time
from sqlalchemy.orm import relationship
from sqlalchemy.sql.sqltypes import TIMESTAMP

class WorkingHours(Base) :
    __tablename__ = "provider_working_hours"

    id = Column(Integer, primary_key = True, nullable = False)

    provider_id = Column(Integer, ForeignKey("users.id", ondelete = "CASCADE"), nullable = False)

    day_of_week = Column (Integer, nullable = False)

    start_time = Column(Time, nullable = False)

    end_time = Column(Time, nullable = False)

    created_at = Column(
        TIMESTAMP(timezone = True),
        nullable = False,
        server_default = text("now()")   
    )
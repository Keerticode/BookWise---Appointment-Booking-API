from app.db.database import Base
from sqlalchemy import Column, Integer, ForeignKey, Date, Time, Boolean, text, UniqueConstraint
from sqlalchemy.sql.sqltypes import TIMESTAMP
from sqlalchemy.orm import relationship


class AvailabilityOverride(Base) :

    __tablename__ = "availability_overrides"

    __table_args__ = (
        UniqueConstraint(
            "provider_id",
            "date",
            name = "unique_provider_override_date"
        ),
    )

    id = Column(Integer, primary_key = True, nullable = False)

    provider_id = Column(
        Integer,
        ForeignKey("users.id", ondelete = "CASCADE"),
        nullable = False
    )

    date = Column(Date, nullable = False)
    is_unavailable = Column(Boolean, nullable = False, server_default=text("false"))
    created_at = Column(TIMESTAMP(timezone = True), nullable = False, server_default = text("now()"))

    periods = relationship("AvailabilityOverridePeriod", back_populates = "override", cascade = "all, delete-orphan")


class AvailabilityOverridePeriod(Base) : 
    __tablename__ = "availability_override_periods"

    id = Column(Integer, primary_key = True, nullable = False)
    override_id = Column(Integer, ForeignKey("availability_overrides.id", ondelete = "CASCADE"), nullable = False)

    start_time = Column(Time, nullable = False)
    end_time = Column(Time, nullable = False)

    override = relationship("AvailabilityOverride", back_populates = "periods")   
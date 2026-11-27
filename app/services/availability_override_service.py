from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.availability_override import(
    AvailabilityOverride,
    AvailabilityOverridePeriod
)

from app.schemas.availability_override import AvailabilityOverrideCreate


def create_availability_override(db : Session, provider_id : int, override_data : AvailabilityOverrideCreate) :

    try :
        existing_override = db.query(AvailabilityOverride).filter(AvailabilityOverride.provider_id == provider_id, AvailabilityOverride.date == override_data.date).first()

        if existing_override :
            raise HTTPException(
                status_code = 400,
                detail = "Override exists for this date"
            )

        new_override = AvailabilityOverride(
            provider_id=provider_id,
            date=override_data.date,
            is_unavailable=override_data.is_unavailable
        )

        db.add(new_override)
        db.flush()

        for period in override_data.periods :
            new_period = AvailabilityOverridePeriod(
                override_id = new_override.id,
                start_time = period.start_time,
                end_time = period.end_time
            )

            db.add(new_period)
    
        db.commit()
        db.refresh(new_override)

        return new_override

    except :
        db.rollback()
        raise
     

def get_availability_override(db : Session, provider_id : int) :
    
    existing_override = db.query(AvailabilityOverride).filter(AvailabilityOverride.provider_id == provider_id).all()

    if not existing_override :
        raise HTTPException(status_code = status.HTTP_404_NOT_FOUND, detail = "No overrides exist for this provider")

    return existing_override


def update_availability_override(db : Session, provider_id : int, override_id : int, override_data : AvailabilityOverrideCreate) :

    existing_override = db.query(AvailabilityOverride).filter(AvailabilityOverride.provider_id == provider_id, AvailabilityOverride.id == override_id).first()

    if not existing_override :
        raise HTTPException(status_code = status.HTTP_404_NOT_FOUND, detail = "No overide exists for this provider")

    duplicate_date = db.query(AvailabilityOverride).filter(
        AvailabilityOverride.provider_id == provider_id,
        AvailabilityOverride.date == override_data.date,
        AvailabilityOverride.id != override_id
    ).first()

    if duplicate_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Another override already exists for this date"
        )

    existing_override.date = override_data.date
    existing_override.is_unavailable = override_data.is_unavailable

    existing_override.periods.clear()

    for period in override_data.periods :
        new_period = AvailabilityOverridePeriod(
            start_time = period.start_time,
            end_time = period.end_time
        )

        existing_override.periods.append(new_period)

    db.commit()
    db.refresh(existing_override)

    return existing_override


def delete_availability_override(db : Session, provider_id : int, override_id : int) :
    existing_override = db.query(AvailabilityOverride).filter(AvailabilityOverride.provider_id == provider_id, AvailabilityOverride.id == override_id).first()

    if not existing_override:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No override exists for this provider"
        )

    db.delete(existing_override)
    db.commit()

    return {"message": "Availability override deleted successfully"}
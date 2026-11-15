from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.working_hours import WorkingHours
from app.schemas.working_hours import WorkingHoursCreate, WorkingHoursOut, WorkingHoursUpdate


def create_working_hours(db: Session, provider_id: int, working_hours : WorkingHoursCreate) :
    #Working hours is validated schedule data sent by provider to create working hours

    overlapping_hours = db.query(WorkingHours).filter(
        WorkingHours.provider_id == provider_id,
        WorkingHours.day_of_week == working_hours.day_of_week,
        WorkingHours.start_time < working_hours.end_time,
        WorkingHours.end_time > working_hours.start_time
    ).first()

    if overlapping_hours :
        raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST, detail = "Working hours overlapped with existing schedule")

    new_working_hours = WorkingHours(
        provider_id = provider_id,
        **working_hours.model_dump()
    )

    db.add(new_working_hours)
    db.commit()
    db.refresh(new_working_hours)

    return new_working_hours


def get_working_hours(db : Session, provider_id: int) :

    working_hours = db.query(WorkingHours).filter(
        WorkingHours.provider_id == provider_id,
        WorkingHours.day_of_week == working_hours.day_of_week
        ).order_by(
            WorkingHours.day_of_week, WorkingHours.start_time
        ).all()

    return working_hours


def update_working_hours(db: Session, provider_id: int, working_hours_id: int, working_hours: WorkingHoursUpdate) :

    existing_hours = (
        db.query(WorkingHours).filter(
            WorkingHours.id == working_hours_id,
            WorkingHours.provider_id == provider_id
        ).first()
    )

    if existing_hours is None : 
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND, 
            detail = "Working hours not found"
        )

    overlapping_hours = (
        db.query(WorkingHours)
        .filter(
            WorkingHours.provider_id == provider_id,
            WorkingHours.day_of_week == working_hours.day_of_week,
            WorkingHours.id != working_hours_id,
            WorkingHours.start_time < working_hours.end_time,
            WorkingHours.end_time > working_hours.start_time
        )
        .first()
    )

    if overlapping_hours:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Working hours overlap with an existing schedule"
        )

    existing_hours.day_of_week = working_hours.day_of_week
    existing_hours.start_time = working_hours.start_time
    existing_hours.end_time = working_hours.end_time

    db.commit()
    db.refresh(existing_hours)

    return existing_hours


def delete_working_hours(db: Session, provider_id: int,  working_hours_id: int) :

    existing_hours = (
        db.query(WorkingHours).filter(
            WorkingHours.id == working_hours_id,
            WorkingHours.provider_id == provider_id
        ).first()
    )

    if existing_hours is None : 
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND, 
            detail = "Working hours not found"
        )

    db.delete(existing_hours)
    db.commit()

    return {"message": "Working hours deleted successfully"}
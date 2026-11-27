from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.services import Service
from app.models.availability import Availabilities
from app.models.working_hours import WorkingHours
from app.models.availability_override import AvailabilityOverride


from app.models.working_hours import WorkingHours
from app.models.availability_override import AvailabilityOverride


def validate_working_hours(db: Session, provider_id: int, start_time, end_time) :

    # 1. Prevent slots from crossing midnight
    if start_time.date() != end_time.date():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Availability slots cannot cross midnight"
        )

    # 2. Check for a date-specific override
    override = db.query(AvailabilityOverride).filter(
        AvailabilityOverride.provider_id == provider_id,
        AvailabilityOverride.date == start_time.date()
    ).first()

    # 3. If an override exists, give it priority
    if override:

        # 3a. Reject if provider marked this date unavailable
        if override.is_unavailable:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provider is unavailable on this date"
            )

        # 3b. Extract slot start and end times
        slot_start = start_time.time().replace(tzinfo=None)
        slot_end = end_time.time().replace(tzinfo=None)

        # 3c. Check whether the slot fits inside any special period
        valid_slot = any(
            slot_start >= period.start_time and
            slot_end <= period.end_time
            for period in override.periods
        )

        if not valid_slot:
            raise HTTPException(
                status_code = status.HTTP_400_BAD_REQUEST,
                detail = "Availability slot must fall within special working hours"
            )

        # Override validation succeeded.
        # Do not check regular weekly working hours.
        return

    # 4. No override exists: use regular weekly working hours
    day_of_week = start_time.weekday()

    provider_hours = db.query(WorkingHours).filter(
        WorkingHours.provider_id == provider_id,
        WorkingHours.day_of_week == day_of_week
    ).all()

    if not provider_hours:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have not configured working hours for this day"
        )

    # 5. Extract slot times
    slot_start = start_time.time().replace(tzinfo=None)
    slot_end = end_time.time().replace(tzinfo=None)

    # 6. Check whether the slot fits inside regular working hours
    valid_slot = any(
        slot_start >= hours.start_time and
        slot_end <= hours.end_time
        for hours in provider_hours
    )

    if not valid_slot:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Availability slot must fall within your working hours"
        )


def create_availability_slot(db : Session, service_id : int, provider_id : int, start_time, end_time) :

    existing_service = db.query(Service).filter(Service.id == service_id, Service.provider_id == provider_id).first()

    if existing_service is None :
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail = "Service not found or you dont own this service"
        )

    validate_working_hours(db, provider_id, start_time, end_time)

    overlapping_slot = db.query(Availabilities).filter(Availabilities.service_id == service_id, Availabilities.start_time < end_time, Availabilities.end_time > start_time).first()

    if overlapping_slot:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This time slot overlaps with an existing slot")

    new_slot = Availabilities(service_id = service_id, start_time = start_time, end_time = end_time, is_available = True)

    db.add(new_slot)
    db.commit()
    db.refresh(new_slot)

    return new_slot


def get_availability_slot(db : Session, provider_id : int) :

    slots = (
        db.query(Availabilities)
        .join(Service, Availabilities.service_id == Service.id)
        .filter(Service.provider_id == provider_id)
        .all()
    )

    return slots


def get_available_slots(db : Session, service_id : int) :

    slots = db.query(Availabilities).filter(Availabilities.service_id == service_id, Availabilities.is_available == True).all()
    return slots


def update_availability(db: Session, slot_id: int, provider_id: int, start_time, end_time) :

    existing_slot = (
        db.query(Availabilities)
        .join(Service, Availabilities.service_id == Service.id)
        .filter(
            Availabilities.id == slot_id,
            Service.provider_id == provider_id
        )
        .first()
    )

    if existing_slot is None:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail = "Availability slot not found"
        )

    # NEW: Validate provider working hours
    validate_working_hours(db, provider_id, start_time, end_time)

    overlapping_slot = db.query(Availabilities).filter(
        Availabilities.service_id == existing_slot.service_id,
        Availabilities.id != slot_id,
        Availabilities.start_time < end_time,
        Availabilities.end_time > start_time
    ).first()

    if overlapping_slot:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This time slot overlaps with an existing slot"
        )

    existing_slot.start_time = start_time
    existing_slot.end_time = end_time

    db.commit()
    db.refresh(existing_slot)

    return existing_slot


def delete_availability(db: Session, slot_id: int, provider_id: int):

    existing_slot = (
        db.query(Availabilities)
        .join(Service, Availabilities.service_id == Service.id)
        .filter(
            Availabilities.id == slot_id,
            Service.provider_id == provider_id
        )
        .first()
    )

    if existing_slot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Availability slot not found"
        )

    db.delete(existing_slot)
    db.commit()

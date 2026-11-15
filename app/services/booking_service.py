from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.models.appointment import Appointments
from app.models.availability import Availabilities
from app.models.services import Service


def create_appointment(db: Session, slot_id: int, customer_id: int):

    try:
        # 1. Find and lock the availability slot
        existing_slot = (db.query(Availabilities)
        .filter(Availabilities.id == slot_id)
        .with_for_update()
        .first()
        )

        # 2. Check whether the slot exists
        if existing_slot is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Availability slot not found"
            )

        # 3. Check whether the slot is available
        if not existing_slot.is_available:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This availability slot is already booked"
            )

        # 4. Create the appointment
        new_appointment = Appointments(
            customer_id=customer_id,
            slot_id=slot_id
        )

        # 5. Mark the slot as unavailable
        existing_slot.is_available = False

        # 6. Save both changes in one transaction
        db.add(new_appointment)
        db.commit()

        # 7. Refresh and return the appointment
        db.refresh(new_appointment)

        return new_appointment

    except HTTPException:
        db.rollback()
        raise
    
    except Exception:
        db.rollback()
        raise


def get_customer_appointments(db: Session, customer_id: int):

    appointments = (
        db.query(Appointments)
        .filter(Appointments.customer_id == customer_id)
        .order_by(Appointments.created_at.desc())
        .all()
    )

    return appointments


def get_provider_appointments(db: Session, provider_id: int):

    appointments = (
        db.query(Appointments)
        .join(
            Availabilities,
            Appointments.slot_id == Availabilities.id
        )
        .join(
            Service,
            Availabilities.service_id == Service.id
        )
        .filter(Service.provider_id == provider_id)
        .order_by(Appointments.created_at.desc())
        .all()
    )

    return appointments


def cancel_appointment(db, appointment_id : int, current_user) :

    try :
        query = db.query(Appointments).filter(Appointments.id == appointment_id)

        if current_user.role == "customer" :
            query = query.filter(Appointments.customer_id == current_user.id)

        elif current_user.role == "provider" :
            query = (query
                .join(Appointments.slot_id == Availabilities.id)
                .join(Service, Availabilities.service_id == Service.id)
                .filter(Service.provider_id == current_user.id) 
            )

        else :
            raise HTTPException(
                status_code = status.HTTP_403_FORBIDDEN,
                detail = "You are not authorized to cancel appointmnets"
            )

        existing_appointment = query.with_for_update().first()

        if existing_appointment is None :
            raise HTTPException(
                status_code = status.HTTP_404_NOT_FOUND,
                detail = "Appointment is not found"
            )

        if existing_appointment.status != "booked" :
            raise HTTPException(
                status_code = status.HTTP_400_BAD_REQUEST,
                detail = "Only booked appointments can be cancelled"
            )

        slot = (
            db.query(Availabilities)
            .filter(Availabilities.id == existing_appointment.slot_id)
            .with_for_update()
            .first()
        )

        if slot.start_time <= datetime.now(timezone.utc):
            raise HTTPException(
                status_code = status.HTTP_400_BAD_REQUEST,
                detail="Cannot cancel an appointment after it has started"
            )

        existing_appointment.status = "cancelled"
        slot.is_available = True

        db.commit()
        db.refresh(existing_appointment)

        return existing_appointment

    except :
        db.rollback()
        raise


def reschedule_appointment(db : Session, appointment_id : int, new_slot_id: int, customer_id: int) :

    try :
        existing_appointment = (db.query(Appointments).filter(Appointments.id == appointment_id, Appointments.customer_id == customer_id)
            .with_for_update()
            .first()
        )

        if existing_appointment is None :
            raise HTTPException(status_code = status.HTTP_404_NOT_FOUND, detail = "Appointment not found")

        if existing_appointment.status != "booked" :
            raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST, detail = "Only booked appointments can be resheduled")

        old_slot_id = existing_appointment.slot_id

        if old_slot_id == new_slot_id :
            raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST, detail = "New slot must be different from the current slot")

        slot_ids = sorted([old_slot_id, new_slot_id])

        slots = (
            db.query(Availabilities)
            .filter(Availabilities.id.in_(slot_ids))
            .order_by(Availabilities.id)
            .with_for_update()
            .all()
        )

        if len(slots) != 2 :
            raise HTTPException(
                status_code = status.HTTP_404_NOT_FOUND,
                detail = "Availability slot not found"  
            )

        old_slot = next(s for s in slots if s.id == old_slot_id)
        new_slot = next(s for s in slots if s.id == new_slot_id)

        if old_slot.start_time <= datetime.now(timezone.utc) :
            raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST, detail = "Cannot reschedule an appointment after it has started")

        if new_slot.start_time <= datetime.now(timezone.utc) :
            raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST, detail = "Cannot reschedule in the past")

        if not new_slot.is_available :
            raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST, detail = "New slot is already booked")

        old_slot.is_available = True
        new_slot.is_available = False

        existing_appointment.slot_id = new_slot_id

        db.commit()
        db.refresh(existing_appointment)

        return existing_appointment

    except :
        db.rollback
        raise


def complete_appointment(db: Session, appointment_id: int, provider_id: int) :
    try : 
        existing_appointment = (
            db.query(Appointments)
            .filter(Appointments.id == appointment_id)
            .with_for_update()
            .first()
        )

        if existing_appointment is None :
            raise HTTPException(status_code = status.HTTP_404_NOT_FOUND, detail = "Appointment not found")

        service_provider = (
            db.query(Service.provider_id)
            .join(
                Availabilities,
                Service.id == Availabilities.service_id
            )
            .filter(
                Availabilities.id == existing_appointment.slot_id
            )
            .scalar()
        )

        if service_provider != provider_id :
            raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST, detail = "You are not authorized to update this appointment")

        slot = (
            db.query(Availabilities)
            .filter(Availabilities.id == existing_appointment.slot_id)
            .with_for_update()
            .first()
        )

        if slot.end_time > datetime.now(timezone.utc) :
            raise HTTPException(
                status_code = status.HTTP_400_BAD_REQUEST, 
                detail = "Appointment cannot be completed before its scheduled end time"
            )

        if existing_appointment.status != "booked":
            raise HTTPException(
                status_code=400,
                detail="Only booked appointments can be completed"
            )

        existing_appointment.status = "completed"

        db.commit()
        db.refresh(existing_appointment)

        return existing_appointment

    except :

        db.rollback()
        raise
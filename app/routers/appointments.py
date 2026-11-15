from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session

from app.db import database
from app.schemas import appointment
from app.services import booking_service
from app.utils import tokens


router = APIRouter(
    prefix="/appointments",
    tags=["appointments"]
)


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_appointment(booking: appointment.AppointmentCreate, db: Session = Depends(database.get_db), current_user=Depends(tokens.get_current_user)) :

    if current_user.role != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only customers can book appointments"
        )

    new_appointment = booking_service.create_appointment(
        db=db,
        slot_id=booking.slot_id,
        customer_id=current_user.id
    )

    return new_appointment


@router.get("/my", response_model = List[appointment.AppointmentOut])
def get_my_appointment(db : Session = Depends(database.get_db), current_user = Depends(tokens.get_current_user)) :

    if current_user.role != "customer" :
        raise HTTPException(
            status_code = status.HTTP_403_FORBIDDEN,
            detail = "Only customers can view their appointments" 
        )

    return booking_service.get_customer_appointments(
        db = db,
        customer_id = current_user.id
    )


@router.get("/provider", response_model = List[appointment.AppointmentOut])
def get_provider_appointment(db : Session = Depends(database.get_db), current_user = Depends(tokens.get_current_user)) :
    if current_user.role != "provider" :
        raise HTTPException(status_code = status.HTTP_403_FORBIDDEN, detail = "Only customers can view their appointments")

    return booking_service.get_provider_appointments(
        db = db,
        provider_id = current_user.id
    )


@router.patch("/{appointment_id}/cancel", response_model = appointment.AppointmentOut)
def cancel_appointment(appointment_id : int, db : Session = Depends(database.get_db), current_user = Depends(tokens.get_current_user)) :
    return booking_service.cancel_appointment(
        db = db,
        appointment_id = appointment_id,
        current_user = current_user
    )

@router.patch("/{appointment_id}/reschedule", response_model=appointment.AppointmentOut)
def reschedule_appointment(appointment_id: int, booking: appointment.AppointmentReschedule, db: Session = Depends(database.get_db), current_user=Depends(tokens.get_current_user)) :
    
    if current_user.role != "customer":
        raise HTTPException(
            status_code = status.HTTP_403_FORBIDDEN,
            detail="Only customers can reschedule appointments"
        )

    return booking_service.reschedule_appointment(
        db=db,
        appointment_id=appointment_id,
        customer_id=current_user.id,
        new_slot_id=booking.new_slot_id
    )


@router.patch("/{appointment_id}/complete", response_model=appointment.AppointmentOut)
def complete_appointment(appointment_id: int, db: Session = Depends(database.get_db), current_user=Depends(tokens.get_current_user)) :

    if current_user.role != "provider":
        raise HTTPException(
            status_code = status.HTTP_403_FORBIDDEN,
            detail="Only providers can complete appointments"
        )

    return booking_service.complete_appointment(
        db=db,
        appointment_id=appointment_id,
        provider_id=current_user.id
    )
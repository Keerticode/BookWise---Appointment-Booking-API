from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.db import database
from app.schemas import working_hours
from app.services import working_hours_service
from app.utils import tokens


router = APIRouter(
    prefix="/working-hours",
    tags=["Working Hours"]
)


# Create working hours
@router.post("/", status_code=status.HTTP_201_CREATED,
             response_model=working_hours.WorkingHoursOut)
def create_working_hours(
    working_hours_data: working_hours.WorkingHoursCreate,
    db: Session = Depends(database.get_db),
    current_user=Depends(tokens.get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only providers can create working hours"
        )

    return working_hours_service.create_working_hours(
        db=db,
        provider_id=current_user.id,
        working_hours=working_hours_data
    )


# Get working hours
@router.get("/", response_model=List[working_hours.WorkingHoursOut])
def get_working_hours(
    db: Session = Depends(database.get_db),
    current_user=Depends(tokens.get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only providers can view working hours"
        )

    return working_hours_service.get_working_hours(
        db=db,
        provider_id=current_user.id
    )


# Update working hours
@router.put("/{working_hours_id}",
            response_model=working_hours.WorkingHoursOut)
def update_working_hours(
    working_hours_id: int,
    working_hours_data: working_hours.WorkingHoursUpdate,
    db: Session = Depends(database.get_db),
    current_user=Depends(tokens.get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only providers can update working hours"
        )

    return working_hours_service.update_working_hours(
        db=db,
        provider_id=current_user.id,
        working_hours_id=working_hours_id,
        working_hours=working_hours_data
    )


# Delete working hours
@router.delete("/{working_hours_id}")
def delete_working_hours(
    working_hours_id: int,
    db: Session = Depends(database.get_db),
    current_user=Depends(tokens.get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only providers can delete working hours"
        )

    return working_hours_service.delete_working_hours(
        db=db,
        provider_id=current_user.id,
        working_hours_id=working_hours_id
    )
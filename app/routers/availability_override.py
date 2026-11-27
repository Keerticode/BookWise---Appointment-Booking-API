
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.utils.token import get_current_user

from app.models.users import User

from app.schemas.availability_override import (
    AvailabilityOverrideCreate,
    AvailabilityOverrideOut
)

from app.services.availability_override_service import (
    create_availability_override,
    get_availability_override,
    update_availability_override,
    delete_availability_override
)


router = APIRouter(
    prefix="/availability-overrides",
    tags=["Availability Overrides"]
)


@router.post(
    "/",
    response_model=AvailabilityOverrideOut,
    status_code=status.HTTP_201_CREATED
)
def create_override(
    override_data: AvailabilityOverrideCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only providers can create availability overrides"
        )

    return create_availability_override(
        db, current_user.id, override_data
    )


@router.get(
    "/",
    response_model=list[AvailabilityOverrideOut]
)
def get_overrides(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only providers can view availability overrides"
        )

    return get_availability_override(db, current_user.id)


@router.put(
    "/{override_id}",
    response_model=AvailabilityOverrideOut
)
def update_override(
    override_id: int,
    override_data: AvailabilityOverrideCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only providers can update availability overrides"
        )

    return update_availability_override(
        db, current_user.id, override_id, override_data
    )


@router.delete("/{override_id}")
def delete_override(
    override_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only providers can delete availability overrides"
        )

    return delete_availability_override(
        db, current_user.id, override_id
    )

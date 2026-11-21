from sqlalchemy import select
from sqlalchemy.orm import Session
from app.dependencies.auth import get_current_user
from app.dependencies.session import get_db
from fastapi import APIRouter, Depends, HTTPException, status
from app.schemas.agency import AgencyRequestSchema, AgencyResponseSchema
from app.models.user import User
from typing import Annotated

from app.models.agency import Agency

router = APIRouter()


@router.post("",
             response_model=AgencyResponseSchema,
            status_code = status.HTTP_201_CREATED
)
def create_agencies(body: AgencyRequestSchema,
                    db: Annotated[Session, Depends(get_db)],
                    current_user: Annotated[User, Depends(get_current_user)],
                    ):

    agency = Agency(name=body.name, user_id=current_user.id)
    db.add(agency)
    db.commit()
    db.refresh(agency)
    return agency

@router.get("/list", response_model=list[AgencyResponseSchema])
def list_agencies(
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[User, Depends(get_current_user)],
):
    user_agencies = db.execute(select(Agency).where(Agency.user_id==current_user.id).order_by(Agency.created_at.desc())).scalars().all()
    return user_agencies

@router.get("/{agency_id}",
            response_model=AgencyResponseSchema)
def get_agency(
        agency_id: int,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[User, Depends(get_current_user)],
):
    requested_agency = db.execute(select(Agency).where(Agency.id==agency_id, Agency.user_id==current_user.id)).scalars().first()
    if requested_agency is None:
        raise HTTPException(status_code=404, detail="Agency not found")
    return requested_agency

@router.put("/{agency_id}",
            response_model=AgencyResponseSchema)
def update_agency(
        agency_id: int,
        body: AgencyRequestSchema,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[User, Depends(get_current_user)]
):
    requested_agency = db.execute(select(Agency).where(Agency.id==agency_id, Agency.user_id==current_user.id)).scalars().first()
    if requested_agency is None:
        raise HTTPException(status_code=404, detail="Agency not found")
    requested_agency.name = body.name
    db.commit()
    db.refresh(requested_agency)
    return requested_agency

@router.delete("/{agency_id}")
def delete_agency(
        agency_id: int,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[User, Depends(get_current_user)]

):
    requested_agency = db.execute(select(Agency).where(Agency.id==agency_id, Agency.user_id==current_user.id)).scalars().first()
    if requested_agency is None:
        raise HTTPException(status_code=404, detail="Agency not found")
    db.delete(requested_agency)
    db.commit()
    return "row deleted successfully"





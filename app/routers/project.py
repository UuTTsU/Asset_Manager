from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.schemas.project import ProjectResponseSchema, ProjectRequestSchema
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.dependencies.session import get_db
from app.models.agency import Agency
from app.models.project import Project

router = APIRouter()

@router.post("",
             response_model=ProjectResponseSchema,
             status_code=status.HTTP_201_CREATED)
def create_projects(
        body: ProjectRequestSchema,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[User, Depends(get_current_user)],
):
    agency = db.execute(select(Agency).where(Agency.id==body.agency_id,Agency.user_id==current_user.id)).scalar_one_or_none()
    if agency is None:
        raise HTTPException(status_code=404, detail="Agency not found")
    project = Project(
        name=body.name,
        agency_id=agency.id,
        description=body.description)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project

@router.get("/list", response_model=list[ProjectResponseSchema])
def list_projects(
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[User, Depends(get_current_user)],
):
    projects = (
        db.execute(
            select(Project)
            .join(Agency)
            .where(Agency.user_id == current_user.id)
            .order_by(Project.created_at.desc())
        )
        .scalars()
        .all()
    )
    return projects

@router.get("/{project_id}",
            response_model=ProjectResponseSchema,)
def get_project(project_id: int,
                db: Annotated[Session, Depends(get_db)],
                current_user: Annotated[User, Depends(get_current_user)]):
    project = (
        db.execute(
            select(Project)
            .join(Agency)
            .where(Agency.user_id == current_user.id, Project.id == project_id)
        )
        .scalars()
        .first()
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.put("/{project_id}",
            response_model=ProjectResponseSchema)
def update_project(
        project_id: int,
        body: ProjectRequestSchema,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[User, Depends(get_current_user)],
):
    project = (
        db.execute(
            select(Project)
            .join(Agency)
            .where(Agency.user_id == current_user.id, Project.id == project_id)
        )
        .scalars()
        .first()
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    project.name = body.name
    project.description = body.description
    db.add(project)
    db.commit()
    db.refresh(project)
    return project

@router.delete("/{project_id}")
def delete_project(
        project_id: int,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[User, Depends(get_current_user)],
):
    project = (
        db.execute(
            select(Project)
            .join(Agency)
            .where(Agency.user_id == current_user.id, Project.id == project_id)
        )
        .scalars()
        .first()
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(project)
    db.commit()
    return f'Project  deleted successfully'



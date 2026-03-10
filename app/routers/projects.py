from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from .. import models, schemas, dependencies, auth
from ..database import get_db

router = APIRouter(prefix="/projects", tags=["projects"])

@router.get("/", response_model=List[schemas.ProjectResponse])
def get_projects(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_active_user)
):
    # Получаем проекты пользователя с подсчетом задач
    projects = db.query(
        models.Project,
        func.count(models.Task.id).label("task_count")
    ).outerjoin(
        models.Task, models.Project.id == models.Task.project_id
    ).filter(
        models.Project.owner_id == current_user.id
    ).group_by(
        models.Project.id
    ).order_by(
        models.Project.created_at.desc()
    ).offset(skip).limit(limit).all()
    
    result = []
    for project, task_count in projects:
        project_dict = schemas.ProjectResponse.model_validate(project)
        project_dict.task_count = task_count
        result.append(project_dict)
    
    return result

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=schemas.ProjectResponse)
def create_project(
    project_data: schemas.ProjectCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_active_user)
):
    db_project = models.Project(
        **project_data.model_dump(),
        owner_id=current_user.id
    )
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    
    response = schemas.ProjectResponse.model_validate(db_project)
    response.task_count = 0
    return response

@router.get("/{project_id}", response_model=schemas.ProjectDetailResponse)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_active_user)
):
    project = dependencies.get_project_or_404(project_id, db, current_user)
    
    # Получаем задачи с именами исполнителей
    tasks = db.query(models.Task).filter(
        models.Task.project_id == project_id
    ).order_by(
        models.Task.created_at.desc()
    ).all()
    
    response = schemas.ProjectDetailResponse.model_validate(project)
    response.tasks = []
    
    for task in tasks:
        task_response = schemas.TaskResponse.model_validate(task)
        if task.assignee:
            task_response.assignee_username = task.assignee.username
        response.tasks.append(task_response)
    
    return response
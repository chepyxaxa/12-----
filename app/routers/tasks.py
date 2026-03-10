from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from .. import models, schemas, dependencies, auth
from ..database import get_db

router = APIRouter(prefix="/tasks", tags=["tasks"])

@router.post("/projects/{project_id}/tasks/", status_code=status.HTTP_201_CREATED, response_model=schemas.TaskResponse)
def create_task(
    project_id: int,
    task_data: schemas.TaskCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_active_user)
):
    # Проверяем доступ к проекту
    project = dependencies.get_project_or_404(project_id, db, current_user)
    
    # Проверяем assignee_id, если указан
    if task_data.assignee_id:
        assignee = db.query(models.User).filter(
            models.User.id == task_data.assignee_id
        ).first()
        if not assignee:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Указанный пользователь не существует"
            )
    
    db_task = models.Task(
        **task_data.model_dump(),
        project_id=project_id
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    
    response = schemas.TaskResponse.model_validate(db_task)
    if db_task.assignee:
        response.assignee_username = db_task.assignee.username
    
    return response

@router.get("/projects/{project_id}/tasks/", response_model=List[schemas.TaskResponse])
def get_tasks(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_active_user)
):
    # Проверяем доступ к проекту
    dependencies.get_project_or_404(project_id, db, current_user)
    
    tasks = db.query(models.Task).filter(
        models.Task.project_id == project_id
    ).order_by(
        models.Task.created_at.desc()
    ).all()
    
    result = []
    for task in tasks:
        task_response = schemas.TaskResponse.model_validate(task)
        if task.assignee:
            task_response.assignee_username = task.assignee.username
        result.append(task_response)
    
    return result

@router.patch("/{task_id}", response_model=schemas.TaskResponse)
def update_task(
    task_id: int,
    task_data: schemas.TaskUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_active_user)
):
    # Получаем задачу
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Задача не найдена"
        )
    
    # Проверяем доступ к проекту задачи
    dependencies.get_project_or_404(task.project_id, db, current_user)
    
    # Проверяем assignee_id, если обновляется
    if task_data.assignee_id is not None:
        if task_data.assignee_id:
            assignee = db.query(models.User).filter(
                models.User.id == task_data.assignee_id
            ).first()
            if not assignee:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Указанный пользователь не существует"
                )
    
    # Обновляем только переданные поля
    update_data = task_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)
    
    db.commit()
    db.refresh(task)
    
    response = schemas.TaskResponse.model_validate(task)
    if task.assignee:
        response.assignee_username = task.assignee.username
    
    return response

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_active_user)
):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Задача не найдена"
        )
    
    # Проверяем доступ к проекту задачи
    dependencies.get_project_or_404(task.project_id, db, current_user)
    
    db.delete(task)
    db.commit()
    
    return None
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from .database import engine, Base
from .routers import auth, projects, tasks
import logging

# Создаем таблицы (только для разработки, в продакшене использовать миграции)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Organizer API",
    description="API для управления проектами и задачами",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем роутеры
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(tasks.router)

# Обработчики ошибок
@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    logging.error(f"Database error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Внутренняя ошибка сервера"}
    )

@app.get("/")
def root():
    return {"message": "Organizer API", "docs": "/docs"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}
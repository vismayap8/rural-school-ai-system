import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import Base, engine
import models  # noqa: F401
from routes.auth import router as auth_router
from routes.textbook import router as textbook_router
from routes.ai import router as ai_router
from services.dataset_service import dataset_status

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Digital Learning Platform API",
    description="Backend for the Class 6 Karnataka State Board teacher portal.",
    version="1.0.0",
)

origins = [
    item.strip()
    for item in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5173,"
        "http://127.0.0.1:5173,"
        "http://localhost:5174,"
        "http://127.0.0.1:5174"
    ).split(",")
    if item.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(textbook_router)
app.include_router(ai_router)


@app.get("/")
def root():
    return {"message": "Digital Learning Platform backend is running."}


@app.get("/health")
def health():
    return {"status": "ok", "dataset": dataset_status()}
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pwdlib import PasswordHash
from database import get_db
from models import Teacher
from schemas import AuthRequest

router = APIRouter(prefix="/auth", tags=["Authentication"])
password_hash = PasswordHash.recommended()

@router.post("/register")
def register(payload: AuthRequest, db: Session = Depends(get_db)):
    if not payload.name or not payload.school:
        raise HTTPException(status_code=400, detail="Teacher name and school are required.")
    existing = db.query(Teacher).filter(Teacher.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    teacher = Teacher(
        name=payload.name.strip(),
        email=payload.email.lower(),
        school=payload.school.strip(),
        medium=payload.medium,
        password_hash=password_hash.hash(payload.password),
    )
    db.add(teacher)
    db.commit()
    db.refresh(teacher)
    return {"message": "Registration successful", "name": teacher.name, "teacher_id": teacher.id}

@router.post("/login")
def login(payload: AuthRequest, db: Session = Depends(get_db)):
    teacher = db.query(Teacher).filter(Teacher.email == payload.email.lower()).first()
    if not teacher or not password_hash.verify(payload.password, teacher.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    return {"message": "Login successful", "name": teacher.name, "teacher_id": teacher.id, "medium": teacher.medium}

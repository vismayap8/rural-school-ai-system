from pydantic import BaseModel, EmailStr, Field
from typing import Optional

class AuthRequest(BaseModel):
    name: Optional[str] = None
    email: EmailStr
    password: str = Field(min_length=6)
    school: Optional[str] = None
    medium: str = "English"

class LearningRequest(BaseModel):
    class_name: str = "Class 6"
    subject: str
    chapter: str
    language: str = "English"
    medium: str = "English"
    interface_language: str = "English"
    format: Optional[str] = "Detailed"
    question: Optional[str] = None
    difficulty: Optional[str] = "Easy"
    number_of_questions: Optional[int] = 5
    total_marks: Optional[int] = 20
    question_type: Optional[str] = "Mixed"
    include_answer_key: Optional[bool] = True
    topic: Optional[str] = None
    explanation: Optional[str] = None
    activity_type: Optional[str] = "Any"

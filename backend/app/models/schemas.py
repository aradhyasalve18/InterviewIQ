from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ExperienceIn(BaseModel):
    organization: str = Field("", max_length=200)
    role: str = Field("", max_length=200)
    duration: str = ""
    description: str = Field("", max_length=3000)
    technologies: list[str] = []
    is_internship: bool = False


class ProjectIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field("", max_length=3000)
    technologies: list[str] = []


class EducationIn(BaseModel):
    degree: str = ""
    institution: str = ""
    year: str = ""


class ProfileIn(BaseModel):
    model_config = ConfigDict(extra="allow")
    name: str = ""
    email: str = ""
    phone: str = ""
    links: list[str] = []
    education: list[EducationIn] = []
    skills: list[str] = []
    experience: list[ExperienceIn] = []
    projects: list[ProjectIn] = []
    certifications: list[str] = []
    summary: str = ""


class InterviewConfig(BaseModel):
    target_role: str = "Full Stack Developer"
    category: Literal["technical", "hr", "mixed"] = "mixed"
    difficulty: Literal["Easy", "Medium", "Hard", "Adaptive"] = "Adaptive"
    duration_minutes: int = Field(30, ge=5, le=90)
    num_questions: int = Field(10, ge=3, le=25)
    answer_mode: Literal["text", "voice"] = "text"


class StartIn(BaseModel):
    resume_id: int
    config: InterviewConfig = InterviewConfig()


class AnswerIn(BaseModel):
    answer: str = Field(..., max_length=4000)
    input_mode: Literal["text", "voice"] = "text"

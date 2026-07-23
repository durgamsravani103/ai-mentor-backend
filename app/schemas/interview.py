from pydantic import BaseModel


class StartInterviewRequest(BaseModel):
    user_id: int


class AnswerRequest(BaseModel):
    user_id: int
    question: str
    answer: str
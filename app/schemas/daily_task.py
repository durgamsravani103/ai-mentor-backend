from pydantic import BaseModel

class TaskResponse(BaseModel):
    id: int
    task_title: str
    completed: bool

    class Config:
        from_attributes = True
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.chat import ChatMessage
from app.schemas.chat import ChatRequest
from app.services.chat_service import generate_career_chat_response

router = APIRouter(prefix="/chat", tags=["Career Chat"])


@router.post("/message")
def chat(data: ChatRequest, db: Session = Depends(get_db)):
    # 1. Save user's incoming message to the database
    user_msg = ChatMessage(
        user_id=data.user_id,
        sender="user",
        message=data.message
    )
    db.add(user_msg)
    db.commit()

    try:
        # 2. Generate response using contextual Placement Mentor service
        ai_response = generate_career_chat_response(db, data.user_id, data.message)
    except Exception as e:
        ai_response = f"Career Mentor Service is temporarily offline: {str(e)}"

    # 3. Save AI's response to the database
    ai_msg = ChatMessage(
        user_id=data.user_id,
        sender="assistant",
        message=ai_response
    )
    db.add(ai_msg)
    db.commit()

    return {
        "success": True,
        "response": ai_response
    }


@router.get("/history/{user_id}")
def get_chat_history(user_id: int, db: Session = Depends(get_db)):
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == user_id)
        .order_by(ChatMessage.timestamp.asc())
        .all()
    )

    return {
        "success": True,
        "history": [
            {
                "id": m.id,
                "sender": m.sender,
                "message": m.message,
                "timestamp": m.timestamp.isoformat() if m.timestamp else None
            }
            for m in messages
        ]
    }


@router.delete("/history/{user_id}")
def delete_chat_history(user_id: int, db: Session = Depends(get_db)):
    db.query(ChatMessage).filter(ChatMessage.user_id == user_id).delete()
    db.commit()

    return {
        "success": True,
        "message": "Chat history cleared successfully"
    }
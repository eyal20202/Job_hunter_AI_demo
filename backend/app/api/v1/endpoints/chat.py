"""
AI Chat/Assistant endpoints
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.models.user import User
from app.api.v1.endpoints.auth import get_current_user
from app.services.chat_service import ChatService

router = APIRouter()


class ChatMessage(BaseModel):
    """Chat message request"""
    message: str
    context: Optional[dict] = None


class ChatResponse(BaseModel):
    """Chat response"""
    response: str
    suggestions: Optional[list] = None


@router.post("/chat", response_model=ChatResponse)
async def chat(
    chat_message: ChatMessage,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Chat with AI assistant about jobs, resume, matching, etc.
    """
    try:
        chat_service = ChatService(db, current_user)
        response = await chat_service.process_message(chat_message.message, chat_message.context)
        return ChatResponse(**response)
    except Exception as e:
        import traceback
        from app.core.logging import logger
        logger.error(f"Error in chat endpoint: {str(e)}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Error processing chat message: {str(e)}")


from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.dependencies import chatbot
from app.observability import CHAT_QUESTIONS

router = APIRouter()
_STATIC = Path(__file__).resolve().parent.parent / "static" / "chat.html"


class ChatIn(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)


class ChatOut(BaseModel):
    reponse: str
    intent: str


@router.get("/chat")
def page_chat():
    return FileResponse(_STATIC, media_type="text/html; charset=utf-8")


@router.post("/chat", response_model=ChatOut)
def poser_question(corps: ChatIn):
    sortie = chatbot().repondre(corps.question)
    CHAT_QUESTIONS.labels(intent=sortie["intent"]).inc()
    return sortie

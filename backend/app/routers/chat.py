from fastapi import APIRouter, HTTPException

from datetime import UTC, datetime

from app.schemas import ChatHistoryResponse, ChatRequest, ChatResponse
from app.services.llm_service import answer_question
from app.store import CHAT_HISTORY, PAPER_STORE

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


async def _answer_question(payload: ChatRequest) -> ChatResponse:
    paper = PAPER_STORE.get(payload.paper_id)
    if paper is None:
        raise HTTPException(status_code=404, detail="Paper not found. Upload a paper first.")

    context = paper.get("text", "")
    answer = answer_question(
        context=context,
        question=payload.question,
        history=[message.model_dump() for message in payload.history],
    )
    CHAT_HISTORY.setdefault(payload.paper_id, []).append(
        {
            "paper_id": payload.paper_id,
            "user_message": payload.question,
            "assistant_response": answer,
            "timestamp": datetime.now(UTC).isoformat(),
        }
    )
    return ChatResponse(answer=answer)


@router.post("/ask", response_model=ChatResponse)
async def ask_question(payload: ChatRequest) -> ChatResponse:
    return await _answer_question(payload)


@router.get("/history/{paper_id}", response_model=ChatHistoryResponse)
async def get_chat_history(paper_id: str) -> ChatHistoryResponse:
    return ChatHistoryResponse(messages=CHAT_HISTORY.get(paper_id, []))

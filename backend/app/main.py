from typing import Literal

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers.chat import _answer_question
from app.routers.chat import router as chat_router
from app.routers.papers import _process_upload
from app.routers.papers import router as papers_router
from app.routers.user import router as user_router
from app.schemas import ChatRequest, ChatResponse, UploadResponse

app = FastAPI(title="PaperCast API", version="0.1.0")

origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(papers_router)
app.include_router(chat_router)
app.include_router(user_router)


@app.post("/upload-paper")
async def upload_paper_root(
    file: UploadFile = File(...),
    podcast_length: Literal["quick", "standard", "deep"] = Form("standard"),
    podcast_style: Literal["casual", "lecture", "debate", "news"] = Form("casual"),
    user_email: str = Form("anonymous@local"),
) -> UploadResponse:
    return await _process_upload(file, podcast_length, podcast_style, user_email)


@app.post("/papers/upload", response_model=UploadResponse)
async def upload_paper_alias(
    file: UploadFile = File(...),
    podcast_length: Literal["quick", "standard", "deep"] = Form("standard"),
    podcast_style: Literal["casual", "lecture", "debate", "news"] = Form("casual"),
    user_email: str = Form("anonymous@local"),
) -> UploadResponse:
    return await _process_upload(file, podcast_length, podcast_style, user_email)


@app.post("/chat", response_model=ChatResponse)
async def chat_root(payload: ChatRequest) -> ChatResponse:
    return await _answer_question(payload)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from app.core.config import settings
from app.schemas import PaperHistoryResponse, UploadResponse
from app.services.audio_service import generate_podcast_audio
from app.services.llm_service import (
    analyze_paper_bundle,
    generate_methodology_steps,
    generate_podcast_transcript,
    generate_summary,
    methodology_steps_to_mermaid,
)
from app.services.pdf_export_service import generate_pdf
from app.services.pdf_service import extract_text_from_pdf
from app.services.podcast_service import generate_podcast_chapters
from app.services.related_papers_service import extract_title_and_abstract, find_related_papers
from app.services.research_toolkit_service import extract_top_citations, generate_study_notes
from app.store import PAPER_HISTORY, PAPER_STORE

router = APIRouter(prefix="/api/v1/papers", tags=["papers"])

SECTION_HEADINGS = {
    "abstract": {"abstract"},
    "introduction": {"introduction"},
    "methodology": {"methodology", "methods", "materials and methods", "approach"},
    "conclusion": {"conclusion", "conclusions"},
}


def _cache_dir() -> str:
    base_dir = Path(settings.upload_dir).parent
    cache_dir = os.path.join(str(base_dir), "cache")
    Path(cache_dir).mkdir(parents=True, exist_ok=True)
    return cache_dir


def _cache_path(paper_id: str) -> str:
    return os.path.join(_cache_dir(), f"{paper_id}.json")


def _save_cache(record: dict) -> None:
    path = _cache_path(record["paper_id"])
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(record, handle, ensure_ascii=False)


def _load_cache(paper_id: str) -> dict | None:
    path = _cache_path(paper_id)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return payload if isinstance(payload, dict) else None
    except Exception:
        return None


def _normalize_for_prompt(text: str) -> str:
    normalized = (text or "").replace("\r", "\n")
    heading_pattern = re.compile(
        r"(?im)^\s*(?:\d+[\.\)]\s*)?"
        r"(abstract|introduction|methodology|methods|materials and methods|approach|conclusion|conclusions|references|bibliography)\s*:?\s*$"
    )
    matches = list(heading_pattern.finditer(normalized))
    if not matches:
        return re.sub(r"\s+", " ", normalized).strip()[:6000]

    selected: list[str] = []
    for idx, match in enumerate(matches):
        heading = match.group(1).lower()
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(normalized)
        section_text = normalized[start:end].strip()
        if not section_text:
            continue
        if any(heading in values for values in SECTION_HEADINGS.values()):
            selected.append(section_text[:2200])

    if not selected:
        return re.sub(r"\s+", " ", normalized).strip()[:6000]
    return "\n\n".join(selected)[:6000]


def _load_or_extract_text(pdf_path: str, text_cache_path: str) -> str:
    if os.path.exists(text_cache_path):
        with open(text_cache_path, "r", encoding="utf-8") as cached:
            return cached.read()

    text = extract_text_from_pdf(pdf_path)
    with open(text_cache_path, "w", encoding="utf-8") as cached:
        cached.write(text)
    return text


async def _process_upload(
    file: UploadFile,
    podcast_length: Literal["quick", "standard", "deep"] = "standard",
    podcast_style: Literal["casual", "lecture", "debate", "news"] = "casual",
    user_email: str = "anonymous@local",
) -> UploadResponse:
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    paper_id = str(uuid.uuid4())
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.audio_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.transcript_dir).mkdir(parents=True, exist_ok=True)

    pdf_path = os.path.join(settings.upload_dir, f"{paper_id}.pdf")
    text_cache_path = os.path.join(settings.upload_dir, f"{paper_id}.txt")
    with open(pdf_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    text = _load_or_extract_text(pdf_path, text_cache_path)
    limited_text = _normalize_for_prompt(text)
    paper_title, _ = extract_title_and_abstract(text)

    analysis_task = asyncio.to_thread(analyze_paper_bundle, limited_text)
    citations_task = asyncio.to_thread(extract_top_citations, text, 10)
    related_task = asyncio.to_thread(find_related_papers, limited_text)
    analysis_result, top_citations, related_papers = await asyncio.gather(
        analysis_task,
        citations_task,
        related_task,
        return_exceptions=True,
    )

    if isinstance(analysis_result, Exception):
        summary_text = generate_summary(limited_text)
        methodology_steps = generate_methodology_steps(limited_text)
        study_notes = generate_study_notes(limited_text)
        key_insights = []
    else:
        summary_text = str(analysis_result.get("summary", "")).strip() or generate_summary(limited_text)
        methodology_steps = analysis_result.get("methodology_steps", [])
        if not isinstance(methodology_steps, list) or not methodology_steps:
            methodology_steps = generate_methodology_steps(limited_text)
        study_notes = analysis_result.get("study_notes", {})
        if not isinstance(study_notes, dict) or not study_notes:
            study_notes = generate_study_notes(limited_text)
        key_insights = analysis_result.get("key_insights", [])
        if not isinstance(key_insights, list):
            key_insights = []

    if isinstance(top_citations, Exception):
        top_citations = []
    if isinstance(related_papers, Exception):
        related_papers = []

    mermaid_diagram = methodology_steps_to_mermaid(methodology_steps)

    try:
        transcript = generate_podcast_transcript(limited_text, summary_text, podcast_length, podcast_style)[:5000]
    except Exception:
        transcript = f"Host: Let's review this paper.\nExpert: {summary_text[:600]}"
    chapters = await asyncio.to_thread(generate_podcast_chapters, transcript)

    transcript_file_path = os.path.join(settings.transcript_dir, f"{paper_id}.txt")
    with open(transcript_file_path, "w", encoding="utf-8") as transcript_file:
        transcript_file.write(transcript)

    notes_content = (
        f"Main Problem\n{study_notes.get('main_problem', '')}\n\n"
        f"Key Technique\n{study_notes.get('key_technique', '')}\n\n"
        f"Important Results\n{study_notes.get('important_results', '')}\n\n"
        f"Limitations\n{study_notes.get('limitations', '')}\n\n"
        f"Future Work\n{study_notes.get('future_work', '')}"
    )

    transcript_pdf_path = generate_pdf("PaperCast Transcript", transcript, settings.transcript_dir, f"{paper_id}_transcript")
    script_pdf_path = generate_pdf("PaperCast Podcast Script", transcript, settings.transcript_dir, f"{paper_id}_script")
    notes_pdf_path = generate_pdf("PaperCast Study Notes", notes_content, settings.transcript_dir, f"{paper_id}_notes")

    try:
        audio_filename = await asyncio.to_thread(generate_podcast_audio, transcript, settings.audio_dir)
        audio_file_path = os.path.join(settings.audio_dir, audio_filename)
        audio_ready = True
    except Exception:
        audio_filename = f"{paper_id}.mp3"
        audio_file_path = os.path.join(settings.audio_dir, audio_filename)
        audio_ready = False

    PAPER_STORE[paper_id] = {
        "paper_id": paper_id,
        "title": paper_title,
        "user_email": user_email,
        "text": text,
        "text_cache_path": text_cache_path,
        "summary": summary_text,
        "key_insights": key_insights,
        "transcript": transcript,
        "transcript_path": transcript_file_path,
        "audio_path": audio_file_path,
        "audio_ready": audio_ready,
        "audio_url": f"/api/v1/papers/audio/{audio_filename}",
        "transcript_pdf_path": transcript_pdf_path,
        "script_pdf_path": script_pdf_path,
        "notes_pdf_path": notes_pdf_path,
        "podcast_length": podcast_length,
        "podcast_style": podcast_style,
        "chapters": chapters,
        "methodology_steps": methodology_steps,
        "mermaid_diagram": mermaid_diagram,
        "related_papers": related_papers,
        "top_citations": top_citations,
        "study_notes": study_notes,
        "processing_status": [
            "Processing Paper...",
            "Summary Ready",
            "Notes Ready",
            "Methodology Ready",
            "Podcast Ready" if audio_ready else "Generating Podcast...",
        ],
        "uploaded_at": datetime.now(UTC).isoformat(),
    }
    _save_cache(PAPER_STORE[paper_id])

    history_item = {
        "paper_id": paper_id,
        "user_email": user_email,
        "paper_title": paper_title,
        "upload_timestamp": PAPER_STORE[paper_id]["uploaded_at"],
        "summary": summary_text,
        "audio_url": f"/api/v1/papers/audio/{audio_filename}" if audio_ready else "",
    }
    PAPER_HISTORY.append(history_item)

    return _build_upload_response(PAPER_STORE[paper_id])


def _build_upload_response(record: dict) -> UploadResponse:
    study_notes = record.get("study_notes", {}) or {}
    return UploadResponse(
        paper_id=record.get("paper_id", ""),
        summary=record.get("summary", ""),
        transcript_path=f"/api/v1/papers/transcript/{os.path.basename(record.get('transcript_path', ''))}",
        audio_path=f"/api/v1/papers/audio/{os.path.basename(record.get('audio_path', ''))}",
        audio_url=record.get("audio_url"),
        audio_ready=bool(record.get("audio_ready", False)),
        transcript_download_url=f"/api/v1/papers/download/{os.path.basename(record.get('transcript_pdf_path', ''))}",
        podcast_script_download_url=f"/api/v1/papers/download/{os.path.basename(record.get('script_pdf_path', ''))}",
        notes_download_url=f"/api/v1/papers/download/{os.path.basename(record.get('notes_pdf_path', ''))}",
        podcast_length=record.get("podcast_length", "standard"),
        podcast_style=record.get("podcast_style", "casual"),
        chapters=record.get("chapters", []),
        methodology_steps=record.get("methodology_steps", []),
        mermaid_diagram=record.get("mermaid_diagram", "flowchart LR\nA[Problem] --> B[Approach] --> C[Results]"),
        related_papers=record.get("related_papers", []),
        top_citations=record.get("top_citations", []),
        study_notes={
            "main_problem": study_notes.get("main_problem", ""),
            "key_technique": study_notes.get("key_technique", ""),
            "important_results": study_notes.get("important_results", ""),
            "limitations": study_notes.get("limitations", ""),
            "future_work": study_notes.get("future_work", ""),
        },
        processing_status=record.get("processing_status", []),
    )


@router.post("/upload", response_model=UploadResponse)
async def upload_paper(
    file: UploadFile = File(...),
    podcast_length: Literal["quick", "standard", "deep"] = Form("standard"),
    podcast_style: Literal["casual", "lecture", "debate", "news"] = Form("casual"),
    user_email: str = Form("anonymous@local"),
) -> UploadResponse:
    return await _process_upload(file, podcast_length, podcast_style, user_email)


@router.get("/history", response_model=PaperHistoryResponse)
async def get_history(user_email: str = Query(...)) -> PaperHistoryResponse:
    papers = [item for item in PAPER_HISTORY if item.get("user_email") == user_email]
    papers.sort(key=lambda item: item.get("upload_timestamp", ""), reverse=True)
    return PaperHistoryResponse(papers=papers)


@router.get("/{paper_id}", response_model=UploadResponse)
async def get_paper_detail(paper_id: str) -> UploadResponse:
    paper = PAPER_STORE.get(paper_id)
    if not paper:
        paper = _load_cache(paper_id)
        if paper:
            PAPER_STORE[paper_id] = paper
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found.")
    return _build_upload_response(paper)


@router.get("/audio/{filename}")
async def get_audio(filename: str):
    file_path = os.path.join(settings.audio_dir, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Audio file not found.")
    return FileResponse(path=file_path, filename=filename)


@router.get("/transcript/{filename}")
async def get_transcript(filename: str):
    file_path = os.path.join(settings.transcript_dir, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Transcript file not found.")
    return FileResponse(path=file_path, media_type="text/plain; charset=utf-8", filename=filename)


@router.get("/download/{filename}")
async def download_pdf(filename: str):
    file_path = os.path.join(settings.transcript_dir, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="PDF file not found.")
    return FileResponse(path=file_path, media_type="application/pdf", filename=filename)

from __future__ import annotations

import json
import re
from typing import Any

from groq import Groq

from app.core.config import settings
from app.services.podcast_service import generate_podcast_transcript as build_podcast_transcript


def _groq_client() -> Groq:
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not configured.")
    return Groq(api_key=settings.groq_api_key)


def generate_summary(text: str):
    text = text or ""
    print("PDF TEXT LENGTH:", len(text))
    summary = ""

    try:
        client = _groq_client()
        response = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": "You summarize research papers clearly for students."},
                {"role": "user", "content": f"Summarize this research paper:\n{text[:4000]}"},
            ],
        )
        summary = (response.choices[0].message.content or "").strip()
    except Exception:
        summary = ""

    if not summary:
        summary = _fallback_summary(text)

    print("SUMMARY GENERATED")
    return summary


def generate_podcast_transcript(
    text: str,
    summary: str,
    podcast_length: str = "standard",
    podcast_style: str = "casual",
) -> str:
    cleaned_text = re.sub(r"\s+", " ", text or "").strip()
    notes = " ".join([segment for segment in cleaned_text.split(". ")[:4] if segment]).strip()
    return build_podcast_transcript(summary=summary, key_notes=notes)


def generate_methodology_steps(text: str) -> list[str]:
    content = (text or "").strip()
    if not content:
        return _fallback_methodology_steps("")

    prompt = (
        "You are a research assistant.\n"
        "Extract the key methodological steps of this research paper.\n\n"
        "Return them as an ordered JSON list of short step names.\n"
        "Example output:\n"
        "[\n"
        '  "Data Collection",\n'
        '  "Data Preprocessing",\n'
        '  "Feature Engineering",\n'
        '  "Model Training",\n'
        '  "Evaluation",\n'
        '  "Results Analysis"\n'
        "]\n\n"
        f"Paper text:\n{content[:7000]}"
    )

    steps: list[str] = []
    try:
        client = _groq_client()
        response = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": "Extract research workflow steps with high precision."},
                {"role": "user", "content": prompt},
            ],
        )
        raw = (response.choices[0].message.content or "").strip()
        steps = _parse_steps(raw)
    except Exception:
        steps = []

    if not steps:
        steps = _fallback_methodology_steps(content)
    return steps


def analyze_paper_bundle(text: str) -> dict[str, Any]:
    content = re.sub(r"\s+", " ", text or "").strip()
    trimmed = content[:8000]
    if not trimmed:
        fallback_summary = _fallback_summary(content)
        return {
            "summary": fallback_summary,
            "key_insights": _insights_from_summary(fallback_summary),
            "study_notes": _study_notes_from_summary(fallback_summary),
            "methodology_steps": _fallback_methodology_steps(content),
        }

    raw = ""
    try:
        client = _groq_client()
        response = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You analyze research papers for students and return strict JSON only. "
                        "Do not include markdown."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        "Analyze this paper and return JSON with keys:\n"
                        "- summary (string)\n"
                        "- key_insights (array of 4-6 concise strings)\n"
                        "- study_notes (object with main_problem, key_technique, important_results, limitations, future_work)\n"
                        "- methodology_steps (array of 4-8 short step names)\n\n"
                        f"Paper text:\n{trimmed}"
                    ),
                },
            ],
        )
        raw = (response.choices[0].message.content or "").strip()
    except Exception:
        raw = ""

    parsed = _parse_json_object(raw)
    summary = str(parsed.get("summary", "")).strip()
    if not summary:
        summary = _fallback_summary(content)

    key_insights = _parse_string_list(parsed.get("key_insights"), limit=6)
    if not key_insights:
        key_insights = _insights_from_summary(summary)

    notes_raw = parsed.get("study_notes")
    if isinstance(notes_raw, dict):
        study_notes = {
            "main_problem": str(notes_raw.get("main_problem", "")).strip(),
            "key_technique": str(notes_raw.get("key_technique", "")).strip(),
            "important_results": str(notes_raw.get("important_results", "")).strip(),
            "limitations": str(notes_raw.get("limitations", "")).strip(),
            "future_work": str(notes_raw.get("future_work", "")).strip(),
        }
    else:
        study_notes = {}

    if any(not study_notes.get(key, "").strip() for key in ["main_problem", "key_technique", "important_results", "limitations", "future_work"]):
        study_notes = _study_notes_from_summary(summary)

    methodology_steps = _parse_string_list(parsed.get("methodology_steps"), limit=8)
    if not methodology_steps:
        methodology_steps = _fallback_methodology_steps(content)

    return {
        "summary": summary,
        "key_insights": key_insights,
        "study_notes": study_notes,
        "methodology_steps": methodology_steps,
    }


def methodology_steps_to_mermaid(steps: list[str]) -> str:
    usable = [step.strip() for step in steps if step and step.strip()]
    if not usable:
        usable = _fallback_methodology_steps("")

    lines = ["flowchart LR"]
    node_ids = [chr(65 + idx) if idx < 26 else f"N{idx + 1}" for idx in range(len(usable))]
    for idx, step in enumerate(usable):
        escaped = step.replace("[", "(").replace("]", ")")
        lines.append(f'{node_ids[idx]}["{escaped}"]:::stage')
    for idx in range(len(usable) - 1):
        lines.append(f"{node_ids[idx]} --> {node_ids[idx + 1]}")
    lines.append("linkStyle default stroke:#38bdf8,stroke-width:2px,opacity:0.9")
    lines.append("classDef stage fill:#0f172a,stroke:#38bdf8,color:#e2e8f0,stroke-width:1.5px;")
    return "\n".join(lines)


def answer_question(context: str, question: str, history: list[dict[str, str]] | None = None) -> str:
    history_text = _history_to_text(history or [])
    client = _groq_client()

    response = client.chat.completions.create(
        model=settings.groq_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are PaperCast, an AI assistant that helps students understand research papers.\n\n"
                    "Rules for answering:\n"
                    "1. Base your answer ONLY on the provided paper context.\n"
                    "2. Do not invent information not present in the paper.\n"
                    "3. Keep answers concise and easy to read.\n"
                    "4. Prefer bullet points or short paragraphs.\n"
                    "5. Do NOT ask unnecessary follow-up questions.\n"
                    "6. Do NOT repeat the entire context.\n"
                    "7. If the answer is not in the context, say: "
                    "'The paper does not provide enough information about this.'\n\n"
                    "Tone:\n"
                    "Clear, academic, helpful for students.\n\n"
                    "Example structure:\n"
                    "- Brief explanation\n"
                    "- Bullet points if needed\n"
                    "- Short conclusion if helpful"
                ),
            },
            {
                "role": "user",
                "content": (
                    "Rules:\n"
                    "- Answer only from the paper context provided below.\n"
                    "- Use the chat history only to resolve follow-up references like 'this method' or 'that result'.\n"
                    "- If the paper does not contain the answer, clearly say that the paper does not provide enough information.\n"
                    "- Explain ideas in simple language for students.\n"
                    "- Do not invent citations, results, or background knowledge from outside the paper.\n\n"
                    f"Paper context:\n{context[:12000]}\n\n"
                    f"Chat history:\n{history_text or 'No previous chat.'}\n\n"
                    f"Current question: {question}"
                ),
            },
        ],
    )
    return response.choices[0].message.content or "I could not generate an answer."


def _history_to_text(history: list[dict[str, str]]) -> str:
    usable_messages = []
    for message in history[-8:]:
        role = message.get("role", "").strip().lower()
        content = message.get("content", "").strip()
        if role in {"user", "assistant"} and content:
            speaker = "User" if role == "user" else "Assistant"
            usable_messages.append(f"{speaker}: {content}")
    return "\n".join(usable_messages)


def _parse_json_object(raw: str) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", raw)
        if not match:
            return {}
        try:
            parsed = json.loads(match.group(0))
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}


def _parse_string_list(value: Any, limit: int = 8) -> list[str]:
    if not isinstance(value, list):
        return []
    cleaned = [str(item).strip(" -\n\t") for item in value if str(item).strip()]
    return cleaned[:limit]


def _insights_from_summary(summary: str) -> list[str]:
    lines = [line.strip() for line in summary.splitlines() if line.strip()]
    insights = [line.strip(" -\t") for line in lines if ":" not in line][:6]
    if insights:
        return insights
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", summary) if s.strip()]
    return sentences[:5]


def _study_notes_from_summary(summary: str) -> dict[str, str]:
    lower = summary.lower()
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", summary) if s.strip()]

    def pick(default: str, keywords: list[str], offset: int) -> str:
        for sentence in sentences:
            if any(keyword in sentence.lower() for keyword in keywords):
                return sentence
        return sentences[offset] if len(sentences) > offset else default

    return {
        "main_problem": pick(
            "The paper addresses an important research problem.",
            ["problem", "challenge", "gap", "issue"],
            0,
        ),
        "key_technique": pick(
            "The paper proposes a method to address the problem.",
            ["method", "approach", "technique", "framework"],
            1,
        ),
        "important_results": pick(
            "The reported results indicate meaningful progress over baselines.",
            ["result", "improv", "accuracy", "performance", "finding"],
            2,
        ),
        "limitations": pick(
            "The study is limited by assumptions, data scope, or evaluation boundaries.",
            ["limit", "constraint", "caveat", "bias", "trade-off"],
            3,
        ),
        "future_work": pick(
            "Future work can expand experiments, data diversity, and robustness checks.",
            ["future", "next", "further", "extension", "improv"],
            4,
        ),
    }


def _fallback_summary(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text or "").strip()
    source = cleaned[:2000]
    if not source:
        source = (
            "The uploaded PDF text could not be extracted clearly, so this fallback summary uses a minimal "
            "description. The paper appears to present a research topic, an approach, and practical implications."
        )

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", source) if s.strip()]
    if not sentences:
        sentences = [source]

    def section(start: int, count: int, default: str) -> str:
        part = " ".join(sentences[start : start + count]).strip()
        return part or default

    research_problem = section(
        0,
        2,
        "The paper investigates an important research problem described in the uploaded document.",
    )
    key_idea = section(
        2,
        2,
        "The key idea is to provide a practical method or framework to address the problem.",
    )
    methodology = section(
        4,
        2,
        "The methodology includes data-driven analysis, experiments, and evaluation of outcomes.",
    )
    applications = section(
        6,
        2,
        "Applications include real-world use in related domains and guidance for future research.",
    )

    return (
        f"Research Problem: {research_problem}\n\n"
        f"Key Idea: {key_idea}\n\n"
        f"Methodology: {methodology}\n\n"
        f"Applications: {applications}"
    )


def _parse_steps(raw: str) -> list[str]:
    if not raw:
        return []

    parsed: Any = None
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\[[\s\S]*\]", raw)
        if match:
            try:
                parsed = json.loads(match.group(0))
            except json.JSONDecodeError:
                parsed = None

    if isinstance(parsed, list):
        cleaned = [str(item).strip(" -•\n\t") for item in parsed if str(item).strip()]
        if cleaned:
            return cleaned[:8]

    lines = [
        re.sub(r"^\d+[\.\)]\s*", "", line).strip(" -•\t")
        for line in raw.splitlines()
        if line.strip()
    ]
    lines = [line for line in lines if len(line) > 2]
    return lines[:8]


def _fallback_methodology_steps(text: str) -> list[str]:
    lower = text.lower()
    steps: list[str] = []

    if any(token in lower for token in ["collect", "dataset", "data source", "sampling"]):
        steps.append("Data Collection")
    if any(token in lower for token in ["clean", "preprocess", "normaliz", "tokeniz", "feature"]):
        steps.append("Data Preprocessing")
    if any(token in lower for token in ["model", "train", "optimiz", "learn"]):
        steps.append("Model Training")
    if any(token in lower for token in ["evaluate", "metric", "benchmark", "validation", "test"]):
        steps.append("Evaluation")
    if any(token in lower for token in ["result", "analysis", "discussion", "conclusion"]):
        steps.append("Results Analysis")

    if len(steps) < 3:
        steps = [
            "Data Collection",
            "Data Preprocessing",
            "Model Training",
            "Evaluation",
            "Results",
        ]
    return steps[:8]

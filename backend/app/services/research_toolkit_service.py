from __future__ import annotations

import json
import re
from typing import Any

from groq import Groq

from app.core.config import settings


def _groq_client() -> Groq:
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not configured.")
    return Groq(api_key=settings.groq_api_key)


def extract_top_citations(text: str, limit: int = 10) -> list[str]:
    source = text or ""
    if not source:
        return []

    heading = re.search(r"(?is)\b(?:references|bibliography|works cited)\b\s*[:\n]?", source)
    if not heading:
        return []

    reference_text = source[heading.end() : heading.end() + 18000]
    if not reference_text.strip():
        return []

    candidates = []
    # Pattern 1: Author et al. (2022) - Title
    for match in re.finditer(
        r"([A-Z][A-Za-z\-]+(?:\s+et al\.)?\s*\(\d{4}\)\s*[–\-:]\s*[^.\n]{8,220})",
        reference_text,
    ):
        candidates.append(match.group(1).strip())

    # Pattern 2: Author, 2021, Title
    for match in re.finditer(
        r"([A-Z][A-Za-z\-]+(?:\s+&\s+[A-Z][A-Za-z\-]+)?(?:\s+et al\.)?,\s*(?:19|20)\d{2}[^.\n]{8,220})",
        reference_text,
    ):
        candidates.append(match.group(1).strip())

    # Pattern 3: bracketed refs [1] ...
    for chunk in re.split(r"(?=\[\d+\])", reference_text):
        line = re.sub(r"\s+", " ", chunk).strip(" -•\n\t")
        if len(line) < 22:
            continue
        if not re.search(r"(?:\(\d{4}\)|(?:19|20)\d{2})", line):
            continue
        candidates.append(line[:220])

    deduped = []
    seen = set()
    for entry in candidates:
        key = entry.lower()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(entry)
        if len(deduped) >= limit:
            break
    return deduped[:limit]


def generate_study_notes(text: str) -> dict[str, str]:
    cleaned = re.sub(r"\s+", " ", text or "").strip()
    if not cleaned:
        return _fallback_study_notes("")

    raw = ""
    try:
        client = _groq_client()
        response = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are helping a student prepare structured study notes from a research paper. "
                        "Return strict JSON only."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        "Extract:\n"
                        "Main Problem\n"
                        "Key Technique\n"
                        "Important Results\n"
                        "Limitations\n"
                        "Future Work\n\n"
                        "Return JSON:\n"
                        "{\n"
                        '  "main_problem": "...",\n'
                        '  "key_technique": "...",\n'
                        '  "important_results": "...",\n'
                        '  "limitations": "...",\n'
                        '  "future_work": "..."\n'
                        "}\n\n"
                        f"Paper text:\n{cleaned[:14000]}"
                    ),
                },
            ],
        )
        raw = (response.choices[0].message.content or "").strip()
    except Exception:
        raw = ""

    parsed = _parse_json_object(raw)
    if not parsed:
        return _fallback_study_notes(cleaned)

    notes = {
        "main_problem": str(parsed.get("main_problem", "")).strip(),
        "key_technique": str(parsed.get("key_technique", "")).strip(),
        "important_results": str(parsed.get("important_results", "")).strip(),
        "limitations": str(parsed.get("limitations", "")).strip(),
        "future_work": str(parsed.get("future_work", "")).strip(),
    }
    if any(not value for value in notes.values()):
        return _fallback_study_notes(cleaned)
    return notes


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


def _fallback_study_notes(text: str) -> dict[str, str]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]

    def part(start: int, fallback: str) -> str:
        chunk = " ".join(sentences[start : start + 2]).strip()
        return chunk or fallback

    return {
        "main_problem": part(0, "The paper addresses a meaningful research problem in its target domain."),
        "key_technique": part(2, "The paper proposes a key technical approach supported by experiments."),
        "important_results": part(4, "The reported results show measurable gains over prior baselines."),
        "limitations": part(6, "Limitations include dataset scope, assumptions, and generalization boundaries."),
        "future_work": part(8, "Future work can expand datasets, improve robustness, and test broader settings."),
    }

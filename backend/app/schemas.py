from pydantic import BaseModel, Field


class RelatedPaper(BaseModel):
    title: str
    authors: str
    summary: str
    link: str


class PodcastChapter(BaseModel):
    time: str
    title: str


class StudyNotes(BaseModel):
    main_problem: str
    key_technique: str
    important_results: str
    limitations: str
    future_work: str


class UploadResponse(BaseModel):
    paper_id: str
    summary: str
    transcript_path: str
    audio_path: str
    audio_url: str | None = None
    audio_ready: bool = False
    transcript_download_url: str
    podcast_script_download_url: str
    notes_download_url: str
    podcast_length: str
    podcast_style: str
    chapters: list[PodcastChapter]
    methodology_steps: list[str]
    mermaid_diagram: str
    related_papers: list[RelatedPaper]
    top_citations: list[str]
    study_notes: StudyNotes
    processing_status: list[str] = Field(default_factory=list)


class PaperHistoryItem(BaseModel):
    paper_id: str
    user_email: str
    paper_title: str
    upload_timestamp: str
    summary: str
    audio_url: str


class PaperHistoryResponse(BaseModel):
    papers: list[PaperHistoryItem]


class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str = Field(..., min_length=1)


class ChatRequest(BaseModel):
    paper_id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1)
    history: list[ChatMessage] = Field(default_factory=list)


class ChatResponse(BaseModel):
    answer: str


class ChatHistoryItem(BaseModel):
    paper_id: str
    user_message: str
    assistant_response: str
    timestamp: str


class ChatHistoryResponse(BaseModel):
    messages: list[ChatHistoryItem]


class UserProfileResponse(BaseModel):
    user_email: str
    name: str
    email: str
    institution: str
    bio: str
    profile_image: str = ""


class UserProfileUpdateRequest(BaseModel):
    user_email: str = Field(..., min_length=3)
    name: str = ""
    institution: str = ""
    bio: str = ""
    profile_image: str = ""

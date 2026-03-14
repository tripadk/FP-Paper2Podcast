export type RelatedPaper = {
  title: string;
  authors: string;
  summary: string;
  link: string;
};

export type PodcastLength = "quick" | "standard" | "deep";
export type PodcastStyle = "casual" | "lecture" | "debate" | "news";

export type PodcastChapter = {
  time: string;
  title: string;
};

export type StudyNotes = {
  main_problem: string;
  key_technique: string;
  important_results: string;
  limitations: string;
  future_work: string;
};

export type UploadResult = {
  paper_id: string;
  summary: string;
  transcript_path: string;
  audio_path: string;
  audio_ready: boolean;
  transcript_download_url: string;
  podcast_script_download_url: string;
  notes_download_url: string;
  podcast_length: PodcastLength;
  podcast_style: PodcastStyle;
  chapters: PodcastChapter[];
  methodology_steps: string[];
  mermaid_diagram: string;
  related_papers: RelatedPaper[];
  top_citations: string[];
  study_notes: StudyNotes;
  processing_status: string[];
};

export type PaperHistoryItem = {
  paper_id: string;
  user_email: string;
  paper_title: string;
  upload_timestamp: string;
  summary: string;
  audio_url: string;
};

export type ChatRequest = {
  paper_id: string;
  question: string;
  history: ChatMessage[];
};

export type ChatResponse = {
  answer: string;
};

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type StoredChatHistory = {
  paper_id: string;
  user_message: string;
  assistant_response: string;
  timestamp: string;
};

export type UserProfile = {
  user_email: string;
  name: string;
  email: string;
  institution: string;
  bio: string;
  profile_image: string;
};

export type UserProfileUpdatePayload = {
  user_email: string;
  name: string;
  institution: string;
  bio: string;
  profile_image?: string;
};

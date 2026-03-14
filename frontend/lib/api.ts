import type {
  ChatMessage,
  PaperHistoryItem,
  PodcastLength,
  PodcastStyle,
  StoredChatHistory,
  UploadResult,
  UserProfile,
  UserProfileUpdatePayload,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_BACKEND_URL;

export async function uploadPaper(
  file: File,
  options: { podcastLength: PodcastLength; podcastStyle: PodcastStyle; userEmail: string }
) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("podcast_length", options.podcastLength);
  formData.append("podcast_style", options.podcastStyle);
  formData.append("user_email", options.userEmail || "anonymous@local");

  const response = await fetch(`${API_BASE}/papers/upload`, {
    method: "POST",
    body: formData
  });

  if (!response.ok) {
    throw new Error("Upload failed");
  }

  return response.json() as Promise<UploadResult>;
}

export async function askPaperQuestion(paperId: string, question: string, history: ChatMessage[]) {
  const response = await fetch(`${API_BASE}/api/v1/chat/ask`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ paper_id: paperId, question, history })
  });

  if (!response.ok) {
    throw new Error(`Q&A failed: ${await readErrorMessage(response)}`);
  }

  return response.json();
}

export async function fetchTranscript(transcriptPath: string) {
  const response = await fetch(`${API_BASE}${transcriptPath}`);

  if (!response.ok) {
    throw new Error(`Transcript failed: ${await readErrorMessage(response)}`);
  }

  return response.text();
}

export async function fetchPaperHistory(userEmail: string) {
  const response = await fetch(`${API_BASE}/api/v1/papers/history?user_email=${encodeURIComponent(userEmail)}`);
  if (!response.ok) {
    throw new Error(`History failed: ${await readErrorMessage(response)}`);
  }
  const payload = (await response.json()) as { papers: PaperHistoryItem[] };
  return payload.papers;
}

export async function fetchPaperDetail(paperId: string) {
  const response = await fetch(`${API_BASE}/api/v1/papers/${paperId}`);
  if (!response.ok) {
    throw new Error(`Paper load failed: ${await readErrorMessage(response)}`);
  }
  return response.json() as Promise<UploadResult>;
}

export async function fetchChatHistory(paperId: string) {
  const response = await fetch(`${API_BASE}/api/v1/chat/history/${paperId}`);
  if (!response.ok) {
    throw new Error(`Chat history failed: ${await readErrorMessage(response)}`);
  }
  const payload = (await response.json()) as { messages: StoredChatHistory[] };
  return payload.messages;
}

export async function fetchUserProfile(userEmail: string, name = "", profileImage = "") {
  const response = await fetch(
    `${API_BASE}/api/v1/user/profile?user_email=${encodeURIComponent(userEmail)}&name=${encodeURIComponent(name)}&profile_image=${encodeURIComponent(profileImage)}`
  );
  if (!response.ok) {
    throw new Error(`Profile load failed: ${await readErrorMessage(response)}`);
  }
  return response.json() as Promise<UserProfile>;
}

export async function updateUserProfile(payload: UserProfileUpdatePayload) {
  const response = await fetch(`${API_BASE}/api/v1/user/profile/update`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(`Profile update failed: ${await readErrorMessage(response)}`);
  }
  return response.json() as Promise<UserProfile>;
}

async function readErrorMessage(response: Response) {
  const rawText = await response.text();
  if (!rawText) {
    return `${response.status} ${response.statusText}`.trim();
  }

  try {
    const parsed = JSON.parse(rawText) as { detail?: string };
    return parsed.detail ?? rawText;
  } catch {
    return rawText;
  }
}

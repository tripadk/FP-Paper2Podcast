"use client";

import { useEffect, useMemo, useState } from "react";
import { useSession, signIn, signOut } from "next-auth/react";
import { Bot, FileUp, LayoutDashboard, LogOut, Sparkles } from "lucide-react";
import Link from "next/link";
import { fetchPaperDetail, fetchPaperHistory } from "@/lib/api";
import { ResearchToolkit } from "@/components/research-toolkit";
import { UploadForm } from "@/components/upload-form";
import { MethodologyDiagram } from "@/components/methodology-diagram";
import { RelatedPapers } from "@/components/related-papers";
import SummaryCard from "@/components/summary-card";
import { PodcastAudioPlayer } from "@/components/audio-player";
import { ChatbotPanel } from "@/components/chatbot";
import { PaperRow } from "@/components/paper-row";
import type { PaperShelfItem } from "@/components/paper-card";
import type { PaperHistoryItem, PodcastLength, PodcastStyle, UploadResult } from "@/lib/types";

export default function DashboardPage() {
  const { data: session, status } = useSession();
  const [result, setResult] = useState<UploadResult | null>(null);
  const [podcastLength, setPodcastLength] = useState<PodcastLength>("standard");
  const [podcastStyle, setPodcastStyle] = useState<PodcastStyle>("casual");
  const [activeTab, setActiveTab] = useState<"overview" | "toolkit">("overview");
  const [history, setHistory] = useState<PaperHistoryItem[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const ready = useMemo(() => status === "authenticated" && !!session, [session, status]);
  const userEmail = session?.user?.email ?? "anonymous@local";
  const recentPapers = useMemo<PaperShelfItem[]>(
    () =>
      history.map((paper) => ({
        id: paper.paper_id,
        title: paper.paper_title,
        description: paper.summary || "Recently uploaded research paper.",
        paperId: paper.paper_id,
      })),
    [history]
  );

  const recommendedPapers = useMemo<PaperShelfItem[]>(
    () =>
      (result?.related_papers ?? []).map((paper, index) => ({
        id: `${paper.link}-${index}`,
        title: paper.title,
        description: paper.summary || "Recommended from semantic similarity.",
        href: paper.link,
      })),
    [result?.related_papers]
  );

  const trendingPapers = useMemo<PaperShelfItem[]>(
    () =>
      (recommendedPapers.length > 0 ? recommendedPapers : recentPapers)
        .slice(0, 8)
        .map((paper, index) => ({
          ...paper,
          id: `${paper.id}-trend-${index}`,
        })),
    [recommendedPapers, recentPapers]
  );

  useEffect(() => {
    if (!ready) return;

    let cancelled = false;
    setHistoryLoading(true);
    fetchPaperHistory(userEmail)
      .then((items) => {
        if (!cancelled) setHistory(items);
      })
      .catch(() => {
        if (!cancelled) setHistory([]);
      })
      .finally(() => {
        if (!cancelled) setHistoryLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [ready, userEmail, result?.paper_id]);

  if (status === "loading") {
    return (
      <main className="app-shell">
        <div className="glass-card animate-fade-in p-10 text-center">
          <p className="text-base text-slate-200">Loading your PaperCast workspace...</p>
        </div>
      </main>
    );
  }

  if (!ready) {
    return (
      <main className="app-shell">
        <section className="glass-card animate-fade-in mx-auto max-w-xl p-10 text-center">
          <h2 className="text-3xl font-semibold text-white">Sign in required</h2>
          <p className="mt-3 text-sm text-slate-300">
            Use Google OAuth to access your PaperCast dashboard and generate podcast-ready paper insights.
          </p>
          <button className="btn-primary mt-6" onClick={() => signIn("google", { callbackUrl: "/dashboard" })}>
            Sign in with Google
          </button>
        </section>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <nav className="glass-card sticky top-4 z-20 mb-6 animate-fade-in px-4 py-3 sm:px-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-sky-400/20 p-2 text-sky-200">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <p className="text-lg font-semibold text-white">PaperCast</p>
              <p className="text-xs text-slate-300">Signed in as {session?.user?.email}</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Link href="/profile" className="nav-pill">
              Profile
            </Link>
            <a href="#dashboard" className="nav-pill">
              <LayoutDashboard className="h-4 w-4" />
              Dashboard
            </a>
            <a href="#upload" className="nav-pill">
              <FileUp className="h-4 w-4" />
              Upload Paper
            </a>
            <a href="#chat" className="nav-pill">
              <Bot className="h-4 w-4" />
              Chat
            </a>
            <button className="nav-pill" onClick={() => setActiveTab("toolkit")}>
              Research Toolkit
            </button>
            <button className="nav-pill" onClick={() => signOut()}>
              <LogOut className="h-4 w-4" />
              Sign Out
            </button>
          </div>
        </div>
      </nav>

      <section id="dashboard" className="glass-card animate-fade-in mb-6 overflow-hidden">
        <div className="relative mx-auto max-w-6xl px-8 py-20 sm:px-10">
          <span className="section-label">
            <Sparkles className="h-3.5 w-3.5" />
            AI Research Workspace
          </span>
          <h1 className="font-hero mt-2 max-w-5xl text-5xl font-semibold leading-[1.1] tracking-tight text-white md:text-6xl">
            Turn dense research papers into{" "}
            <span className="bg-gradient-to-r from-blue-400 to-indigo-300 bg-clip-text text-transparent">summaries</span>
            ,{" "}
            <span className="bg-gradient-to-r from-cyan-300 to-blue-500 bg-clip-text text-transparent">podcasts</span>
            , and answer-ready{" "}
            <span className="bg-gradient-to-r from-sky-300 to-violet-300 bg-clip-text text-transparent">insights</span>
            .
          </h1>
          <p className="mt-4 max-w-3xl text-lg leading-8 text-gray-300">
            PaperCast extracts key concepts, generates a student-friendly podcast transcript, and lets you chat with
            grounded context from your uploaded paper.
          </p>
          <div className="mt-6 flex flex-wrap gap-2 text-xs text-sky-100">
            <span className="rounded-full border border-sky-300/40 bg-sky-500/10 px-3 py-1">Summary Intelligence</span>
            <span className="rounded-full border border-sky-300/40 bg-sky-500/10 px-3 py-1">Podcast Narration</span>
            <span className="rounded-full border border-sky-300/40 bg-sky-500/10 px-3 py-1">Context-Aware Chat</span>
          </div>
        </div>
      </section>

      <section id="upload" className="mb-8">
        <UploadForm
          onComplete={setResult}
          userEmail={userEmail}
          podcastLength={podcastLength}
          podcastStyle={podcastStyle}
          onPodcastLengthChange={setPodcastLength}
          onPodcastStyleChange={setPodcastStyle}
        />
      </section>

      <section className="mt-12">
        <h2 className="mb-4 text-xl font-semibold text-white">Recently Uploaded Papers</h2>
        {historyLoading ? (
          <p className="text-sm text-slate-300">Loading papers...</p>
        ) : recentPapers.length === 0 ? (
          <p className="text-sm text-slate-300">No uploaded papers yet.</p>
        ) : (
          <PaperRow
            papers={recentPapers}
            onView={async (paperId) => {
              const detail = await fetchPaperDetail(paperId);
              setResult(detail);
            }}
          />
        )}
      </section>

      <section className="mt-12">
        <h2 className="mb-4 text-xl font-semibold text-white">Recommended Papers</h2>
        {recommendedPapers.length === 0 ? (
          <p className="text-sm text-slate-300">Upload a paper to get recommendation rows.</p>
        ) : (
          <PaperRow papers={recommendedPapers} />
        )}
      </section>

      <section className="mt-12">
        <h2 className="mb-4 text-xl font-semibold text-white">Trending Research</h2>
        {trendingPapers.length === 0 ? (
          <p className="text-sm text-slate-300">Trending papers will appear here.</p>
        ) : (
          <PaperRow
            papers={trendingPapers}
            onView={async (paperId) => {
              const detail = await fetchPaperDetail(paperId);
              setResult(detail);
            }}
          />
        )}
      </section>

      <section className="mb-6 flex flex-wrap gap-2">
        <button
          className={`btn-secondary ${activeTab === "overview" ? "border-sky-300/70 bg-sky-500/15" : ""}`}
          onClick={() => setActiveTab("overview")}
        >
          Overview
        </button>
        <button
          className={`btn-secondary ${activeTab === "toolkit" ? "border-sky-300/70 bg-sky-500/15" : ""}`}
          onClick={() => setActiveTab("toolkit")}
        >
          Research Toolkit
        </button>
      </section>

      {activeTab === "overview" ? (
        <section className="grid gap-6 lg:grid-cols-2">
          <div className="animate-fade-in" style={{ animationDelay: "60ms" }}>
            <span className="section-label">Section 1 - Research Paper Summary</span>
            <SummaryCard title="Research Paper Summary" content={result?.summary ?? ""} />
            <div className="mt-6">
              <span className="section-label">Methodology Diagram</span>
              <MethodologyDiagram
                steps={result?.methodology_steps ?? null}
                mermaidCode={result?.mermaid_diagram ?? null}
              />
            </div>
            <div className="mt-6">
              <span className="section-label">Related Papers</span>
              <RelatedPapers papers={result?.related_papers ?? null} />
            </div>
          </div>

          <div className="animate-fade-in" style={{ animationDelay: "120ms" }}>
            <span className="section-label">Section 2 - Podcast Player</span>
            <PodcastAudioPlayer
              audioPath={result?.audio_path ?? null}
              audioReady={result?.audio_ready ?? false}
              processingStatus={result?.processing_status ?? []}
              transcriptPath={result?.transcript_path ?? null}
              transcriptDownloadUrl={result?.transcript_download_url ?? null}
              podcastScriptDownloadUrl={result?.podcast_script_download_url ?? null}
              chapters={result?.chapters ?? []}
              podcastLength={result?.podcast_length ?? podcastLength}
              podcastStyle={result?.podcast_style ?? podcastStyle}
              onPodcastLengthChange={setPodcastLength}
              onPodcastStyleChange={setPodcastStyle}
            />
          </div>
        </section>
      ) : (
        <section className="animate-fade-in">
          <span className="section-label">Research Toolkit</span>
          <ResearchToolkit
            topCitations={result?.top_citations ?? null}
            studyNotes={result?.study_notes ?? null}
            notesDownloadUrl={result?.notes_download_url ?? null}
          />
        </section>
      )}

      <section id="chat" className="mt-6 animate-fade-in" style={{ animationDelay: "180ms" }}>
        <span className="section-label">Section 3 - Chatbot</span>
        <div className="glass-card p-0">
          <ChatbotPanel paperId={result?.paper_id ?? null} />
        </div>
      </section>
    </main>
  );
}

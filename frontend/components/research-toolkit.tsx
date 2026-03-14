"use client";

import { Download, Library } from "lucide-react";
import { backendAssetUrl } from "@/lib/backend-url";
import type { StudyNotes } from "@/lib/types";

type Props = {
  topCitations: string[] | null;
  studyNotes: StudyNotes | null;
  notesDownloadUrl: string | null;
};

export function ResearchToolkit({ topCitations, studyNotes, notesDownloadUrl }: Props) {
  const pdfUrl = notesDownloadUrl ? backendAssetUrl(notesDownloadUrl) : null;
  const noteEntries = studyNotes
    ? [
        { title: "Main Problem", value: studyNotes.main_problem },
        { title: "Key Technique", value: studyNotes.key_technique },
        { title: "Important Results", value: studyNotes.important_results },
        { title: "Limitations", value: studyNotes.limitations },
        { title: "Future Work", value: studyNotes.future_work },
      ]
    : [];

  return (
    <section className="space-y-6">
      <section className="glass-card p-6 sm:p-8">
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>
            <h2 className="text-2xl font-semibold text-white">Top Citations</h2>
            <p className="mt-1 text-sm text-slate-300">Most referenced works extracted from the uploaded paper.</p>
          </div>
          <div className="rounded-2xl border border-white/20 bg-white/10 p-3 text-sky-200">
            <Library className="h-5 w-5" />
          </div>
        </div>
        {!topCitations || topCitations.length === 0 ? (
          <p className="text-sm text-slate-300">No references detected.</p>
        ) : (
          <ul className="custom-scrollbar max-h-[260px] space-y-2 overflow-y-auto pr-2 text-sm text-slate-100">
            {topCitations.map((citation, idx) => (
              <li key={`${citation}-${idx}`} className="rounded-xl border border-white/10 bg-white/5 px-3 py-2">
                {citation}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="glass-card p-6 sm:p-8">
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>
            <h2 className="text-2xl font-semibold text-white">Study Notes</h2>
            <p className="mt-1 text-sm text-slate-300">Structured revision notes for assignments and exam prep.</p>
          </div>
          {pdfUrl && (
            <a className="btn-secondary" href={pdfUrl} download>
              <Download className="h-4 w-4" />
              Download Notes (PDF)
            </a>
          )}
        </div>
        {!studyNotes ? (
          <p className="text-sm text-slate-300">Upload a paper to generate study notes.</p>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            {noteEntries.map((entry) => (
              <article key={entry.title} className="rounded-xl border border-white/15 bg-slate-950/35 p-4">
                <h3 className="text-xs font-semibold uppercase tracking-[0.14em] text-sky-200">{entry.title}</h3>
                <p className="mt-2 text-sm leading-7 text-slate-100">{entry.value}</p>
              </article>
            ))}
          </div>
        )}
      </section>
    </section>
  );
}

"use client";

import type { ChatCitation } from "@/lib/api";

/** What the table needs to reveal a cited row. */
export interface CitationTarget {
  targetRow: string | null;
  page: number;
  docYear: number;
}

export interface CitationPillProps {
  citation: ChatCitation;
  onCite: (target: CitationTarget) => void;
}

/** A source pill; clicking it highlights the matching slab row. */
export function CitationPill({ citation, onCite }: CitationPillProps) {
  const row = citation.target_row ?? null;
  const rowLabel = row ?? `page ${citation.page}`;
  return (
    <button
      type="button"
      className="cite"
      data-testid="citation-pill"
      title={`Highlight the source row for ${rowLabel}`}
      aria-label={`Highlight source row ${rowLabel} (${citation.doc_year}, page ${citation.page})`}
      onClick={() => onCite({ targetRow: row, page: citation.page, docYear: citation.doc_year })}
    >
      {citation.doc_year} - p. {citation.page}
    </button>
  );
}

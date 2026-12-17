"use client";

import { useEffect, useRef, useState } from "react";
import type { DiffResponse, SimulateResponse, SlabSet } from "@/lib/api";
import { filingStatusLabel } from "@/lib/labels";
import { formatCurrency, formatPercent, formatSignedCurrency } from "@/lib/format";
import { bracketColor } from "@/lib/palette";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Table } from "./ui/table";

/** What a citation pill asks the table to reveal. */
export interface HighlightTarget {
  targetRow: string | null;
  page: number;
}

export interface SlabTableProps {
  slabs: SlabSet[];
  simResult: SimulateResponse | null;
  priorResult?: SimulateResponse | null;
  compare?: boolean;
  diffResult?: DiffResponse | null;
  diffError?: string | null;
  confidence?: "full" | "partial" | null;
  warnings?: string[];
  highlightTarget?: HighlightTarget | null;
  onFlashDone?: () => void;
  loading?: boolean;
  error?: string | null;
  onRetry?: () => void;
  documentCount?: number;
  yearLabel?: string;
  /** How long the citation highlight lasts (2.2 s in production). */
  flashMs?: number;
}

const COLUMNS = [
  "Tax Rate (%)",
  "Income Bracket",
  "Taxable in Bucket",
  "Tax Owed",
  "YoY Threshold Delta",
  "Provenance",
];

/** The extracted slabs with bucket math, provenance and the citation flash. */
export function SlabTable({
  slabs,
  simResult,
  priorResult = null,
  compare = false,
  diffResult = null,
  diffError = null,
  confidence = null,
  warnings = [],
  highlightTarget = null,
  onFlashDone,
  loading = false,
  error = null,
  onRetry,
  documentCount = 0,
  yearLabel,
  flashMs = 2200,
}: SlabTableProps) {
  const [flashed, setFlashed] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const onFlashDoneRef = useRef(onFlashDone);

  useEffect(() => {
    onFlashDoneRef.current = onFlashDone;
  }, [onFlashDone]);

  const slabSet = slabs[0];
  const brackets = [...(slabSet?.brackets ?? [])].sort((a, b) => a.min_income - b.min_income);
  const marginalRate =
    simResult !== null && simResult.taxable_income > 0 ? simResult.marginal_rate : null;
  const diffByRate = new Map(
    (diffResult?.brackets ?? []).map((bracket) => [bracket.rate_pct, bracket.threshold_delta]),
  );
  const priorCaps = brackets.map((bracket) =>
    bracket.max_income == null
      ? null
      : bracket.max_income - (diffByRate.get(bracket.rate_pct) ?? 0),
  );

  useEffect(() => {
    if (!highlightTarget) {
      return;
    }
    const root = containerRef.current;
    if (!root) {
      return;
    }
    const rows = Array.from(root.querySelectorAll<HTMLElement>("tbody tr[data-bracket-id]"));
    const match =
      (highlightTarget.targetRow
        ? rows.find((row) => row.dataset.bracketId === highlightTarget.targetRow)
        : undefined) ??
      rows.find((row) => Number(row.dataset.sourcePage) === highlightTarget.page) ??
      rows[0];
    if (!match) {
      onFlashDoneRef.current?.();
      return;
    }
    match.scrollIntoView({ block: "center", behavior: "smooth" });
    match.focus({ preventScroll: true });
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      onFlashDoneRef.current?.();
      return;
    }
    setFlashed(match.dataset.bracketId ?? "");
    const handle = setTimeout(() => {
      setFlashed(null);
      onFlashDoneRef.current?.();
    }, flashMs);
    return () => clearTimeout(handle);
  }, [highlightTarget, flashMs]);

  const title = `Extracted Tax Slabs - ${
    yearLabel ?? (slabSet ? `Tax Year ${slabSet.tax_year}` : "No Year")
  }${slabSet ? ` - ${filingStatusLabel(slabSet.filing_status)}` : ""}`;

  const hasRows = brackets.length > 0;

  return (
    <section className="card table-card" aria-label="Extracted tax slabs" ref={containerRef}>
      <div className="table-head">
        <div>
          <div className="card-title">{title}</div>
          <div className="card-sub">
            {compare
              ? "Bracket column shows Prior Year -> Uploaded Year thresholds - KPIs use uploaded-year slabs."
              : "Parsed from the uploaded document - every threshold traceable to its source page."}
          </div>
        </div>
        {confidence === "partial" ? (
          <span data-testid="slab-partial">
            <Badge
              tone="amber"
              title={
                warnings.join("; ") || "Some tables could not be extracted; review the source."
              }
            >
              Partial extraction
            </Badge>
          </span>
        ) : hasRows ? (
          <Badge tone="positive">Verified extraction</Badge>
        ) : null}
      </div>

      {error ? (
        <div className="state-panel state-panel--error" data-testid="slab-error" role="alert">
          <strong>Could not load slabs</strong>
          <span>{error}</span>
          {onRetry ? (
            <Button size="sm" onClick={onRetry}>
              Retry
            </Button>
          ) : null}
        </div>
      ) : loading && !hasRows ? (
        <div className="state-panel" data-testid="slab-loading" aria-busy="true">
          <span className="skeleton" style={{ width: "80%" }} />
          <span className="skeleton" style={{ width: "65%" }} />
          <span className="skeleton" style={{ width: "72%" }} />
        </div>
      ) : !hasRows ? (
        <div className="state-panel" data-testid="slab-empty">
          <strong>No slabs yet</strong>
          <span>Upload a PDF to see the extracted brackets.</span>
        </div>
      ) : (
        <Table label="Extracted tax slabs">
          <colgroup>
            <col style={{ width: "18%" }} />
            <col style={{ width: "21%" }} />
            <col style={{ width: "16%" }} />
            <col style={{ width: "12%" }} />
            <col style={{ width: "15%" }} />
            <col style={{ width: "18%" }} />
          </colgroup>
          <thead>
            <tr>
              {COLUMNS.map((column, index) => (
                <th
                  key={column}
                  scope="col"
                  className={index > 1 && index < 5 ? "r" : undefined}
                  style={index === 4 && compare ? { color: "#059669" } : undefined}
                >
                  {column}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="num">
            {brackets.map((bracket, index) => {
              const bucket = simResult?.buckets?.find((item) => item.rate_pct === bracket.rate_pct);
              const isMarginal = marginalRate !== null && bracket.rate_pct === marginalRate;
              const delta = diffByRate.get(bracket.rate_pct);
              const priorUpper = priorCaps[index];
              const priorLower = index === 0 ? 0 : priorCaps[index - 1];
              return (
                <tr
                  key={bracket.bracket_id}
                  data-bracket-id={bracket.bracket_id}
                  data-source-page={bracket.source_page}
                  data-rate={bracket.rate_pct}
                  data-testid={`slab-row-${bracket.rate_pct}`}
                  tabIndex={-1}
                  className={[
                    isMarginal ? "is-marginal" : "",
                    flashed === bracket.bracket_id ? "flash" : "",
                  ]
                    .filter(Boolean)
                    .join(" ")}
                >
                  <td data-label="Tax rate">
                    <span
                      className="rate-dot"
                      style={{ background: bracketColor(index) }}
                      aria-hidden="true"
                    />
                    <span className="rate">{formatPercent(bracket.rate_pct, 0)}</span>
                    {isMarginal ? (
                      <span className="here" data-testid="slab-marginal">
                        YOU ARE HERE
                      </span>
                    ) : null}
                  </td>
                  <td className="bracket" data-label="Income bracket">
                    {compare && bracket.max_income != null && priorUpper != null ? (
                      <>
                        <span className="old">
                          {formatCurrency(priorLower ?? 0)}-{formatCurrency(priorUpper)}
                        </span>
                        <span className="arrow" aria-hidden="true">
                          {" -> "}
                        </span>
                        <b style={{ color: "#0F172A" }}>
                          {formatCurrency(bracket.min_income)}-{formatCurrency(bracket.max_income)}
                        </b>
                      </>
                    ) : bracket.max_income == null ? (
                      <>{formatCurrency(bracket.min_income)} and above</>
                    ) : (
                      <>
                        {formatCurrency(bracket.min_income)} - {formatCurrency(bracket.max_income)}
                      </>
                    )}
                  </td>
                  <td
                    className={`r${bucket?.in_bucket ? "" : " muted-cell"}`}
                    data-label="Taxable in bucket"
                  >
                    {bucket?.in_bucket ? formatCurrency(bucket.in_bucket) : "-"}
                  </td>
                  <td
                    className={`r${bucket?.owed ? "" : " muted-cell"}`}
                    data-label="Tax owed"
                    style={bucket?.owed ? { fontWeight: 700 } : undefined}
                  >
                    {bucket?.owed ? formatCurrency(bucket.owed) : "-"}
                  </td>
                  <td
                    className={`r delta${compare ? "" : " dim"}`}
                    data-label="YoY threshold delta"
                  >
                    {delta === undefined ? "-" : formatSignedCurrency(delta)}
                  </td>
                  <td className="prov" data-label="Provenance">
                    p. {bracket.source_page} <Badge tone="positive">Verified</Badge>
                  </td>
                </tr>
              );
            })}
          </tbody>
          <tfoot>
            <tr className="num">
              <td
                colSpan={2}
                style={{ color: "#475569", fontSize: 12, textTransform: "uppercase" }}
              >
                Total
              </td>
              <td className="r" data-testid="slab-total-taxable">
                {formatCurrency(simResult?.taxable_income)}
              </td>
              <td className="r" data-testid="slab-total-tax">
                {formatCurrency(simResult?.tax)}
              </td>
              <td className="r delta" data-testid="slab-total-delta">
                {compare && simResult && priorResult
                  ? `${formatSignedCurrency(simResult.tax - priorResult.tax)} tax`
                  : "-"}
              </td>
              <td className="prov" data-testid="slab-total-docs" style={{ fontWeight: 500 }}>
                {documentCount} docs indexed
              </td>
            </tr>
          </tfoot>
        </Table>
      )}

      {diffError ? (
        <div className="state-panel state-panel--error" data-testid="diff-error" role="alert">
          <strong>Year-over-year compare unavailable</strong>
          <span>{diffError}</span>
        </div>
      ) : null}

      <p className="foot-note" style={{ padding: "0 20px 16px" }}>
        Figures apply the standard deduction only - no credits, capital-gains rates, or state tax.
        Citation pills in the copilot highlight the exact source row above.
      </p>
    </section>
  );
}

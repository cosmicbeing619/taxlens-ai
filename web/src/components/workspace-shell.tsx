"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  apiClient,
  describeError,
  isCancelled,
  type DiffResponse,
  type ExtractionAccepted,
  type FilingStatus,
} from "@/lib/api";
import { filingStatusLabel, yearModeLabel, type YearMode } from "@/lib/labels";
import { useChat } from "@/hooks/use-chat";
import { useSimulate } from "@/hooks/use-simulate";
import { useSlabs } from "@/hooks/use-slabs";
import { useTabSession } from "@/hooks/use-tab-session";
import { CopilotDock } from "./copilot-dock";
import { KpiCards } from "./kpi-cards";
import { Navbar } from "./navbar";
import { SimulatorPanel } from "./simulator-panel";
import { SlabTable, type HighlightTarget } from "./slab-table";
import { Badge } from "./ui/badge";
import type { CitationTarget } from "./citation-pill";

interface UploadNotice {
  tone: "error" | "info";
  message: string;
}

/** The distinct tax years an upload produced, ascending. */
function yearsOf(result: ExtractionAccepted): number[] {
  const years = (result.slab_sets ?? []).map((slabSet) => slabSet.tax_year);
  return Array.from(new Set(years)).sort((a, b) => a - b);
}

/** "tax year 2025", "tax years 2024 and 2025", or "" when there is no year. */
function formatYears(years: number[]): string {
  if (years.length === 0) {
    return "";
  }
  if (years.length === 1) {
    return `tax year ${years[0]}`;
  }
  return `tax years ${years.slice(0, -1).join(", ")} and ${years.at(-1)}`;
}

/** The whole split-pane workspace: shared state for the three panes. */
export function WorkspaceShell() {
  const [yearMode, setYearMode] = useState<YearMode>("uploaded");
  const [filingStatus, setFilingStatus] = useState<FilingStatus>("single");
  const [income, setIncome] = useState(120_000);
  const [confidence, setConfidence] = useState<"full" | "partial" | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploadNotice, setUploadNotice] = useState<UploadNotice | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  // Retained tax years in successful-upload completion order (most recent
  // last). The server keeps at most two; an upload that adds a third year
  // evicts the oldest here too, so only retained years are ever shown.
  const [retainedYears, setRetainedYears] = useState<number[]>([]);
  // Tax year of the most recent successful upload (R-01). The default
  // Uploaded Year view selects this year while it is still retained, even
  // when an earlier upload left a greater retained year behind.
  const [justUploadedYear, setJustUploadedYear] = useState<number | null>(null);
  const [highlightTarget, setHighlightTarget] = useState<HighlightTarget | null>(null);
  const [diffResult, setDiffResult] = useState<DiffResponse | null>(null);
  const [diffError, setDiffError] = useState<string | null>(null);

  // Register this tab and heartbeat the session for as long as it stays open.
  useTabSession();

  const sortedRetainedYears = [...retainedYears].sort((a, b) => a - b);
  // Documents currently retained (R-02): the server retains one document per
  // retained tax year (a duplicate year is refused), so the retained-year
  // count is the retained-document count. Deriving it here - instead of a
  // cumulative per-page-load upload counter - means an eviction decreases
  // the count the badge, slab table, and copilot show.
  const retainedDocumentCount = sortedRetainedYears.length;
  // The uploaded side is the greater retained year and the prior side the
  // lesser retained year - never the uploaded year minus one (FR6.5).
  const uploadedYear = sortedRetainedYears.at(-1);
  const priorYear = sortedRetainedYears.length >= 2 ? sortedRetainedYears[0] : undefined;
  // The default Uploaded Year view shows the just-uploaded year (R-01); it
  // falls back to the greater retained year before any upload, or once the
  // just-uploaded year is no longer retained. Compare keeps using the
  // greater retained year as its later side.
  const defaultUploadedYear =
    justUploadedYear !== null && sortedRetainedYears.includes(justUploadedYear)
      ? justUploadedYear
      : uploadedYear;
  // "Prior" is the other retained year relative to the uploaded view, not
  // always the lesser year: uploading an older year most recently would
  // otherwise show that same year in both views. Compare keeps the
  // chronological lesser/greater pair above.
  const otherRetainedYear = sortedRetainedYears.find((year) => year !== defaultUploadedYear);
  const effectiveYear =
    yearMode === "prior"
      ? (otherRetainedYear ?? defaultUploadedYear)
      : yearMode === "compare"
        ? uploadedYear
        : defaultUploadedYear;

  const slabsState = useSlabs({ taxYear: effectiveYear, filingStatus, refreshKey });
  const slabs = slabsState.slabs;

  // Years the store already holds (for example on the first load) are retained.
  useEffect(() => {
    const slabYears = Array.from(new Set(slabs.map((slabSet) => slabSet.tax_year)));
    if (slabYears.length === 0) {
      return;
    }
    setRetainedYears((current) => {
      const merged = [...current];
      for (const year of slabYears) {
        if (!merged.includes(year)) {
          merged.push(year);
        }
      }
      return merged.length === current.length ? current : merged;
    });
  }, [slabs]);

  // Cross-tab reconciliation (R-04, FR5.2/FR7.1): an upload in another tab
  // shares this store, so it can evict a year this already-open tab is
  // showing. The merge effect above only ever adds years, so on focus /
  // visibility regain this tab asks the server what it actually holds and
  // replaces its retained set: years the server no longer holds stop
  // showing in the badge, context line and slab footer, and years uploaded
  // elsewhere join the set. The unfiltered /slabs listing alone cannot
  // enumerate the retained pair (the real server answers it with the
  // latest year's slabs only), so it is used to discover candidate years
  // and every candidate - retained here or newly listed - is then probed
  // by tax year; a year counts as retained only when the server returns a
  // slab set for that exact year.
  const reconcilingRef = useRef(false);
  const reconcileRetainedYears = useCallback(async () => {
    if (reconcilingRef.current) {
      return;
    }
    reconcilingRef.current = true;
    try {
      const knownYears = [...retainedYears];
      const listed = await apiClient.fetchSlabs();
      const candidates = Array.from(
        new Set([...knownYears, ...listed.map((slabSet) => slabSet.tax_year)]),
      );
      const probed = await Promise.all(
        candidates.map(async (year) => {
          const sets = await apiClient.fetchSlabs({ taxYear: year });
          return sets.some((slabSet) => slabSet.tax_year === year);
        }),
      );
      const stillRetained = candidates.filter((_, index) => probed[index]);
      const evicted = new Set(candidates.filter((year) => !stillRetained.includes(year)));
      setRetainedYears((current) => {
        // Replace evicted years rather than merging over them; a year this
        // tab uploaded while the probes ran is not a candidate, so it is
        // untouched by the eviction filter.
        const reconciled = current.filter((year) => !evicted.has(year));
        for (const year of stillRetained) {
          if (!reconciled.includes(year)) {
            reconciled.push(year);
          }
        }
        const unchanged =
          reconciled.length === current.length &&
          reconciled.every((year, index) => year === current[index]);
        return unchanged ? current : reconciled;
      });
      // Refetch the slab pane for the (possibly new) effective year.
      setRefreshKey((key) => key + 1);
    } catch {
      // A cancelled or failed probe must not guess: keep the current view.
      // The next focus/visibility regain retries the reconciliation.
    } finally {
      reconcilingRef.current = false;
    }
  }, [retainedYears]);

  useEffect(() => {
    const handleFocus = (): void => {
      void reconcileRetainedYears();
    };
    const handleVisibilityChange = (): void => {
      if (document.visibilityState === "visible") {
        void reconcileRetainedYears();
      }
    };
    window.addEventListener("focus", handleFocus);
    document.addEventListener("visibilitychange", handleVisibilityChange);
    return () => {
      window.removeEventListener("focus", handleFocus);
      document.removeEventListener("visibilitychange", handleVisibilityChange);
    };
  }, [reconcileRetainedYears]);

  const simulation = useSimulate({
    income,
    filingStatus,
    taxYear: effectiveYear,
    enabled: slabs.length > 0,
  });
  const priorSimulation = useSimulate({
    income,
    filingStatus,
    taxYear: priorYear,
    enabled: yearMode === "compare" && priorYear !== undefined && slabs.length > 0,
  });

  // Compare YoY also asks /diff for the threshold deltas.
  useEffect(() => {
    if (yearMode !== "compare" || uploadedYear === undefined || priorYear === undefined) {
      setDiffResult(null);
      setDiffError(null);
      return;
    }
    let active = true;
    setDiffError(null);
    apiClient
      .diff({ priorYear, uploadedYear, filingStatus })
      .then((value) => {
        if (active) {
          setDiffResult(value);
        }
      })
      .catch((reason: unknown) => {
        if (!active || isCancelled(reason)) {
          return;
        }
        setDiffResult(null);
        setDiffError(describeError(reason));
      });
    return () => {
      active = false;
    };
  }, [yearMode, uploadedYear, priorYear, filingStatus]);

  const applyExtraction = useCallback((result: ExtractionAccepted) => {
    const years = yearsOf(result);
    // Completion order, most recent last; the server retains only the two
    // most recently uploaded years, so a third year evicts the oldest.
    setRetainedYears((current) =>
      [...current.filter((year) => !years.includes(year)), ...years].slice(-2),
    );
    // A successful upload selects its own year(s) in the default view: the
    // greatest year it produced, or no selection when it produced none.
    setJustUploadedYear(years.at(-1) ?? null);
    setConfidence(result.confidence);
    setWarnings(result.warnings ?? []);
    const yearText = formatYears(years);
    setUploadNotice({
      tone: "info",
      message: `Indexed ${result.slab_sets?.length ?? 0} slab set(s)${
        yearText ? ` for ${yearText}` : ""
      } from the document.`,
    });
    setRefreshKey((key) => key + 1);
  }, []);

  const applyUploadError = useCallback((reason: unknown) => {
    if (isCancelled(reason)) {
      return;
    }
    setUploadNotice({ tone: "error", message: describeError(reason) });
  }, []);

  const uploadFile = useCallback(
    async (file: File) => {
      setUploading(true);
      setUploadNotice({
        tone: "info",
        message: `Indexing "${file.name}" - extracting tables, this can take up to a minute...`,
      });
      try {
        applyExtraction(await apiClient.uploadDocument(file));
      } catch (reason) {
        applyUploadError(reason);
      } finally {
        setUploading(false);
      }
    },
    [applyExtraction, applyUploadError],
  );

  const chat = useChat();

  const handleSend = useCallback(
    (text: string) => {
      void chat.send(text, {
        filingStatus,
        taxYear: effectiveYear,
        income,
      });
    },
    [chat, filingStatus, effectiveYear, income],
  );

  const handleCite = useCallback((target: CitationTarget) => {
    setHighlightTarget({ targetRow: target.targetRow, page: target.page });
  }, []);

  const handleFlashDone = useCallback(() => setHighlightTarget(null), []);

  const contextYear =
    yearMode === "compare" && priorYear !== undefined && uploadedYear !== undefined
      ? ` (${priorYear} vs ${uploadedYear})`
      : effectiveYear !== undefined
        ? ` (${effectiveYear})`
        : "";
  const contextLine = `${yearModeLabel(yearMode)}${contextYear} - ${filingStatusLabel(
    filingStatus,
  )} filer - Standard deduction applied`;
  const retainedYearLabel =
    sortedRetainedYears.length > 0 ? ` - TY ${sortedRetainedYears.join(", ")}` : "";
  const compareUnavailable = yearMode === "compare" && priorYear === undefined;
  const chatDisabled = slabs.length === 0;

  return (
    <div>
      <Navbar
        yearMode={yearMode}
        onYearModeChange={setYearMode}
        filingStatus={filingStatus}
        onFilingStatusChange={setFilingStatus}
        onUploadFile={(file) => void uploadFile(file)}
        onUploadRejected={(message) => setUploadNotice({ tone: "error", message })}
        uploading={uploading}
        notice={
          uploadNotice ? (
            <span
              className={`notice ${uploadNotice.tone === "error" ? "notice-error" : "notice-info"}`}
              role={uploadNotice.tone === "error" ? "alert" : "status"}
              data-testid="upload-notice"
            >
              {uploadNotice.message}
            </span>
          ) : null
        }
      />

      <div className="split">
        <main className="left" id="left-pane" aria-label="Tax analysis">
          <div className="left-head">
            <div>
              <h1 className="left-title">Tax slab analysis</h1>
              <p className="left-context num" data-testid="context-line">
                {contextLine}
              </p>
            </div>
            {slabs.length > 0 || retainedDocumentCount > 0 ? (
              <span data-testid="extraction-badge">
                <Badge
                  tone={confidence === "partial" ? "amber" : "positive"}
                  title={warnings.join("; ") || undefined}
                >
                  {confidence === "partial" ? "Extraction partial" : "Extraction verified"} -{" "}
                  {retainedDocumentCount} docs{retainedYearLabel}
                </Badge>
              </span>
            ) : null}
          </div>

          <section className="kpis" aria-label="Key tax figures">
            <KpiCards
              income={income}
              simResult={simulation.result}
              priorResult={priorSimulation.result}
              compare={yearMode === "compare"}
              loading={simulation.loading}
            />
          </section>

          <SimulatorPanel
            income={income}
            onIncomeChange={setIncome}
            simResult={simulation.result}
            loading={simulation.loading}
            error={simulation.error}
          />

          <SlabTable
            slabs={slabs}
            simResult={simulation.result}
            priorResult={priorSimulation.result}
            compare={yearMode === "compare"}
            diffResult={diffResult}
            diffError={
              compareUnavailable
                ? "Upload two tax years to compare them; fewer than two years are retained."
                : diffError
            }
            confidence={confidence}
            warnings={warnings}
            highlightTarget={highlightTarget}
            onFlashDone={handleFlashDone}
            loading={slabsState.loading}
            error={slabsState.error}
            onRetry={slabsState.reload}
            documentCount={retainedDocumentCount}
            yearLabel={yearModeLabel(yearMode)}
          />

          <p className="foot-note">
            Local-only workspace: no document text leaves this machine. The copilot answers from the
            indexed documents and the deterministic calculator.
          </p>
        </main>

        <aside className="right" aria-label="Grounded Tax Copilot chat">
          <CopilotDock
            messages={chat.messages}
            pending={chat.pending}
            documentCount={retainedDocumentCount}
            disabled={chatDisabled}
            onSend={handleSend}
            onReset={chat.reset}
            onCite={handleCite}
          />
        </aside>
      </div>
    </div>
  );
}

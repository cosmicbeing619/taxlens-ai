import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SlabTable, type SlabTableProps } from "@/components/slab-table";
import { sampleDiff, samplePriorSim, sampleSim, sampleSlabs } from "./setup";

function renderTable(props: Partial<SlabTableProps> = {}) {
  return render(<SlabTable slabs={sampleSlabs} simResult={sampleSim} {...props} />);
}

describe("SlabTable", () => {
  it("renders one row per bracket with bucket math, provenance and totals", () => {
    renderTable();
    expect(screen.getAllByTestId(/^slab-row-/)).toHaveLength(3);
    const row = screen.getByTestId("slab-row-22");
    expect(row).toHaveTextContent("22%");
    expect(row).toHaveTextContent("$54,000");
    expect(row).toHaveTextContent("$11,880");
    expect(row).toHaveTextContent("p. 4");
    expect(screen.getByTestId("slab-total-taxable")).toHaveTextContent("$105,000");
    expect(screen.getByTestId("slab-total-tax")).toHaveTextContent("$17,760");
    expect(screen.getByTestId("slab-total-docs")).toHaveTextContent("0 docs indexed");
  });

  it("marks exactly the marginal bracket with YOU ARE HERE", () => {
    renderTable();
    expect(screen.getAllByTestId("slab-marginal")).toHaveLength(1);
    expect(screen.getByTestId("slab-row-22")).toHaveClass("is-marginal");
    expect(screen.getByTestId("slab-row-10")).not.toHaveClass("is-marginal");
  });

  it("shows dash cells and zero totals before a simulation result", () => {
    renderTable({ simResult: null });
    expect(screen.getByTestId("slab-row-10")).toHaveTextContent("-");
    expect(screen.getByTestId("slab-total-tax")).toHaveTextContent("$0");
    expect(screen.queryByTestId("slab-marginal")).not.toBeInTheDocument();
  });

  it("shows prior -> uploaded thresholds and deltas in compare mode", () => {
    renderTable({ compare: true, diffResult: sampleDiff, priorResult: samplePriorSim });
    const row = screen.getByTestId("slab-row-10");
    expect(row).toHaveTextContent("$0-$11,675");
    expect(row).toHaveTextContent("$0-$12,000");
    expect(row).toHaveTextContent("+$325");
    expect(screen.getByTestId("slab-total-delta")).toHaveTextContent("-$240 tax");
  });

  it("renders an unbounded final bracket as 'and above'", () => {
    const slabs = [
      {
        ...sampleSlabs[0],
        brackets: [
          {
            bracket_id: "br-top",
            rate_pct: 37,
            min_income: 115000,
            max_income: null,
            source_page: 5,
            source_table_id: "tbl-1",
          },
        ],
      },
    ];
    renderTable({ slabs, simResult: null, compare: true, diffResult: sampleDiff });
    expect(screen.getByTestId("slab-row-37")).toHaveTextContent("$115,000 and above");
  });

  it("flashes and focuses the cited row, then reports done", async () => {
    const onFlashDone = vi.fn();
    const { rerender } = renderTable({ flashMs: 20, onFlashDone });
    rerender(
      <SlabTable
        slabs={sampleSlabs}
        simResult={sampleSim}
        flashMs={20}
        onFlashDone={onFlashDone}
        highlightTarget={{ targetRow: "br-22", page: 4 }}
      />,
    );
    const row = screen.getByTestId("slab-row-22");
    await waitFor(() => expect(row).toHaveClass("flash"));
    expect(row).toHaveFocus();
    await waitFor(() => expect(onFlashDone).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(row).not.toHaveClass("flash"));
  });

  it("falls back to the citation's source page when the row id is unknown", async () => {
    renderTable({
      highlightTarget: { targetRow: "a-section-title", page: 4 },
      flashMs: 20,
    });
    await waitFor(() => expect(screen.getByTestId("slab-row-10")).toHaveFocus());
  });

  it("skips the flash under reduced motion but still focuses the row", async () => {
    vi.spyOn(window, "matchMedia").mockImplementation(
      (query: string) =>
        ({
          matches: query.includes("prefers-reduced-motion"),
          media: query,
          onchange: null,
          addListener: () => undefined,
          removeListener: () => undefined,
          addEventListener: () => undefined,
          removeEventListener: () => undefined,
          dispatchEvent: () => false,
        }) as MediaQueryList,
    );
    const onFlashDone = vi.fn();
    renderTable({
      highlightTarget: { targetRow: "br-22", page: 4 },
      onFlashDone,
    });
    const row = screen.getByTestId("slab-row-22");
    await waitFor(() => expect(row).toHaveFocus());
    expect(row).not.toHaveClass("flash");
    expect(onFlashDone).toHaveBeenCalled();
  });

  it("renders the empty state", () => {
    renderTable({ slabs: [] });
    expect(screen.getByTestId("slab-empty")).toHaveTextContent("No slabs yet");
  });

  it("renders skeleton rows while loading", () => {
    renderTable({ slabs: [], loading: true });
    expect(screen.getByTestId("slab-loading")).toHaveAttribute("aria-busy", "true");
  });

  it("renders the error state with a retry action", () => {
    const onRetry = vi.fn();
    renderTable({ error: "The request failed (HTTP 500).", onRetry });
    expect(screen.getByTestId("slab-error")).toHaveTextContent("The request failed (HTTP 500).");
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("shows the partial badge with its warnings as the tooltip", () => {
    renderTable({ confidence: "partial", warnings: ["Table 3 could not be read."] });
    const badge = screen.getByTestId("slab-partial");
    expect(badge).toHaveTextContent("Partial extraction");
    expect(badge.querySelector(".badge")).toHaveAttribute("title", "Table 3 could not be read.");
  });

  it("shows a /diff failure in its own panel", () => {
    renderTable({ diffError: "No persisted slabs for tax year 2024 (single)." });
    expect(screen.getByTestId("diff-error")).toHaveTextContent("No persisted slabs for tax year");
  });
});

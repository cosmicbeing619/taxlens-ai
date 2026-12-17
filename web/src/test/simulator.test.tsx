import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { SimulateResponse } from "@/lib/api";
import { KpiCards } from "@/components/kpi-cards";
import { SimulatorPanel } from "@/components/simulator-panel";
import { sampleSim } from "./setup";

const zeroSim: SimulateResponse = {
  tax: 0,
  effective_rate: 0,
  marginal_rate: 0,
  taxable_income: 0,
  deduction: 15000,
  buckets: [
    { rate_pct: 10, in_bucket: 0, owed: 0 },
    { rate_pct: 12, in_bucket: 0, owed: 0 },
    { rate_pct: 22, in_bucket: 0, owed: 0 },
  ],
};

function renderSimulator(
  panel: Partial<Parameters<typeof SimulatorPanel>[0]> = {},
  kpis: Partial<Parameters<typeof KpiCards>[0]> = {},
) {
  const onIncomeChange = vi.fn();
  const utils = render(
    <>
      <KpiCards income={120000} simResult={sampleSim} {...kpis} />
      <SimulatorPanel
        income={120000}
        onIncomeChange={onIncomeChange}
        simResult={sampleSim}
        {...panel}
      />
    </>,
  );
  return { onIncomeChange, ...utils };
}

describe("KpiCards and SimulatorPanel", () => {
  it("renders the mockup's KPI figures", () => {
    renderSimulator();
    expect(screen.getByTestId("kpi-effective")).toHaveTextContent("14.8%");
    expect(screen.getByTestId("kpi-marginal")).toHaveTextContent("22.0%");
    expect(screen.getByTestId("kpi-tax")).toHaveTextContent("$17,760");
    expect(screen.getAllByText("$15,000").length).toBeGreaterThan(0);
    expect(screen.getByTestId("income-big")).toHaveTextContent("$120,000");
  });

  it("updates income from the slider and the preset chips", () => {
    const { onIncomeChange } = renderSimulator();
    fireEvent.change(screen.getByTestId("income-slider"), { target: { value: "210000" } });
    expect(onIncomeChange).toHaveBeenLastCalledWith(210000);

    fireEvent.click(screen.getByTestId("preset-350000"));
    expect(onIncomeChange).toHaveBeenLastCalledWith(350000);
    expect(screen.getByTestId("preset-120000")).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByTestId("preset-65000")).toHaveAttribute("aria-pressed", "false");
  });

  it("sizes each bar segment by its share of gross income", () => {
    renderSimulator();
    expect(screen.getByTestId("bar-deduction")).toHaveStyle({ width: "12.5%" });
    expect(screen.getByTestId("bar-segment-10")).toHaveStyle({ width: "10%" });
    expect(screen.getByTestId("bar-segment-22")).toHaveStyle({ width: "45%" });
  });

  it("shows the zero-income state with zero KPIs", () => {
    renderSimulator({ income: 0, simResult: zeroSim }, { income: 0, simResult: zeroSim });
    expect(screen.getByTestId("kpi-tax")).toHaveTextContent("$0");
    expect(screen.getByTestId("bar-zero")).toHaveTextContent(
      "Move the slider to fill the brackets",
    );
    expect(screen.getByText(/No income yet/)).toBeInTheDocument();
  });

  it("renders the 422 message inline under the KPIs", () => {
    renderSimulator({ error: "No slabs for tax year 2025 and status single." });
    expect(screen.getByTestId("simulator-error")).toHaveTextContent(
      "No slabs for tax year 2025 and status single.",
    );
  });

  it("shows a prior-year delta chip only in compare mode", () => {
    const { unmount } = renderSimulator({}, { compare: true, priorResult: sampleSim });
    expect(screen.getByTestId("kpi-tax-delta")).toHaveTextContent("+$0 vs prior year");
    unmount();

    renderSimulator({}, { compare: false, priorResult: sampleSim });
    expect(screen.queryByTestId("kpi-tax-delta")).not.toBeInTheDocument();
  });

  it("marks a worse prior-year delta as negative", () => {
    renderSimulator({}, { compare: true, priorResult: { ...sampleSim, tax: 16000 } });
    const chip = screen.getByTestId("kpi-tax-delta");
    expect(chip).toHaveTextContent("+$1,760 vs prior year");
    expect(chip).toHaveClass("delta-chip-negative");
  });

  it("shows skeletons before the first simulation result", () => {
    renderSimulator({ simResult: null, loading: true }, { simResult: null, loading: true });
    expect(screen.getByTestId("simulator-loading")).toHaveTextContent("Recalculating...");
    expect(screen.getByTestId("kpi-effective").querySelector(".skeleton")).not.toBeNull();
    expect(screen.getByTestId("bar-loading")).toBeInTheDocument();
  });

  it("says no taxable income when the deduction covers the income", () => {
    renderSimulator({ simResult: zeroSim }, { simResult: zeroSim });
    expect(screen.getByText("no taxable income yet")).toBeInTheDocument();
  });
});

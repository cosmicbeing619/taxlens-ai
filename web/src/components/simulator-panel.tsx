"use client";

import type { SimulateResponse } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { BracketBar } from "./bracket-bar";
import { IncomeSlider } from "./income-slider";
import { PresetChips } from "./preset-chips";
import { ReconciliationStrip } from "./reconciliation-strip";

export interface SimulatorPanelProps {
  income: number;
  onIncomeChange: (value: number) => void;
  simResult: SimulateResponse | null;
  loading?: boolean;
  /** The 422 or transport message, shown under the chips. */
  error?: string | null;
}

/** Slider, chips, reconciliation and bracket bar in one card. */
export function SimulatorPanel({
  income,
  onIncomeChange,
  simResult,
  loading = false,
  error = null,
}: SimulatorPanelProps) {
  return (
    <section className="card sim" aria-label="Interactive tax simulator">
      <div className="sim-head">
        <div>
          <div className="card-title">Interactive Tax Simulator</div>
          <div className="card-sub">
            Drag the slider - KPIs, bracket fill, and the slab table recalculate live.
          </div>
        </div>
        <div>
          <div className="income-big num" data-testid="income-big">
            {formatCurrency(income)}
          </div>
          <div className="income-cap">Gross annual income</div>
        </div>
      </div>

      <IncomeSlider value={income} onChange={onIncomeChange} />
      <PresetChips value={income} onPick={onIncomeChange} />

      {error ? (
        <p className="notice notice-error" role="alert" data-testid="simulator-error">
          {error}
        </p>
      ) : null}
      {loading ? (
        <p className="card-sub" data-testid="simulator-loading">
          Recalculating...
        </p>
      ) : null}

      <ReconciliationStrip income={income} simResult={simResult} />
      <BracketBar income={income} simResult={simResult} />
    </section>
  );
}

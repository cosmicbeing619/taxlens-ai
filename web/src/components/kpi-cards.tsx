"use client";

import type { SimulateResponse } from "@/lib/api";
import { formatCurrency, formatPercent, formatSignedCurrency } from "@/lib/format";

export interface KpiCardsProps {
  income: number;
  simResult: SimulateResponse | null;
  priorResult?: SimulateResponse | null;
  compare?: boolean;
  loading?: boolean;
}

function KpiSkeleton() {
  return <span className="skeleton" style={{ width: "70%", height: 30 }} />;
}

/** Effective rate, marginal bracket and estimated total tax. */
export function KpiCards({
  income,
  simResult,
  priorResult = null,
  compare = false,
  loading = false,
}: KpiCardsProps) {
  const taxable = simResult?.taxable_income ?? 0;
  const showDelta = compare && simResult !== null && priorResult !== null;
  const delta = showDelta ? simResult.tax - priorResult.tax : 0;

  return (
    <>
      <div className="card kpi">
        <div className="kpi-label">Effective Tax Rate</div>
        <div className="kpi-value num" data-testid="kpi-effective">
          {loading && !simResult ? <KpiSkeleton /> : formatPercent(simResult?.effective_rate)}
        </div>
        <div className="kpi-sub num">
          of <b>{formatCurrency(income)}</b> gross income
        </div>
      </div>

      <div className="card kpi">
        <div className="kpi-label">Marginal Tax Bracket</div>
        <div className="kpi-value num" data-testid="kpi-marginal">
          {loading && !simResult ? <KpiSkeleton /> : formatPercent(simResult?.marginal_rate)}
        </div>
        <div className="kpi-sub num">
          {taxable > 0 ? (
            <>
              on your next <b>$1</b> of income
            </>
          ) : (
            "no taxable income yet"
          )}
        </div>
      </div>

      <div className="card kpi">
        <div className="kpi-label">Estimated Total Tax</div>
        <div className="kpi-value num">
          <span data-testid="kpi-tax">
            {loading && !simResult ? <KpiSkeleton /> : formatCurrency(simResult?.tax)}
          </span>
          {showDelta ? (
            <span
              className={`delta-chip num${delta > 0 ? " delta-chip-negative" : ""}`}
              data-testid="kpi-tax-delta"
            >
              {formatSignedCurrency(delta)} vs prior year
            </span>
          ) : null}
        </div>
        <div className="kpi-sub num">
          Standard Deduction: <b>{formatCurrency(simResult?.deduction)}</b>
        </div>
      </div>
    </>
  );
}

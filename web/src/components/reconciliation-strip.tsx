"use client";

import type { SimulateResponse } from "@/lib/api";
import { formatCurrency } from "@/lib/format";

export interface ReconciliationStripProps {
  income: number;
  simResult: SimulateResponse | null;
}

/** Gross - standard deduction = taxable income, plus take-home. */
export function ReconciliationStrip({ income, simResult }: ReconciliationStripProps) {
  const deduction = simResult?.deduction ?? 0;
  const taxable = simResult?.taxable_income ?? 0;
  const takeHome = Math.max(0, income - (simResult?.tax ?? 0));

  return (
    <div className="recon num" aria-live="polite" data-testid="reconciliation">
      <span>
        Gross <b>{formatCurrency(income)}</b>
      </span>
      <span className="op" aria-hidden="true">
        -
      </span>
      <span>
        Standard deduction <b>{formatCurrency(deduction)}</b>
      </span>
      <span className="op" aria-hidden="true">
        =
      </span>
      <span>
        Taxable income <b>{formatCurrency(taxable)}</b>
      </span>
      <span style={{ marginLeft: "auto" }}>
        Take-home after tax <b style={{ color: "#059669" }}>{formatCurrency(takeHome)}</b>
      </span>
    </div>
  );
}

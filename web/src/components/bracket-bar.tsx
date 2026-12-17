"use client";

import type { SimulateResponse } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { bracketColor } from "@/lib/palette";

export interface BracketBarProps {
  income: number;
  simResult: SimulateResponse | null;
}

interface Segment {
  key: string;
  label: string;
  amount: number;
  color: string | null;
  testId: string;
}

/** The stacked bar: deduction first, then each filled bracket. */
export function BracketBar({ income, simResult }: BracketBarProps) {
  const header = (
    <div className="bar-label">
      <span>How your income fills each bracket</span>
      <span className="num">{formatCurrency(income)} gross</span>
    </div>
  );

  if (income <= 0) {
    const deduction = simResult?.deduction ?? 0;
    return (
      <div className="bar-wrap" data-testid="bar-zero">
        {header}
        <div className="stack">
          <div className="stack-empty">Move the slider to fill the brackets</div>
        </div>
        <div className="legend">
          <span>
            No income yet - the standard deduction covers the first {formatCurrency(deduction)}.
          </span>
        </div>
      </div>
    );
  }

  if (!simResult) {
    return (
      <div className="bar-wrap" data-testid="bar-loading">
        {header}
        <div className="stack">
          <div className="stack-empty">Waiting for the simulator...</div>
        </div>
      </div>
    );
  }

  const total = Math.max(income, 1);
  const deduction = Math.min(income, simResult.deduction);
  const segments: Segment[] = [
    ...(deduction > 0
      ? [
          {
            key: "deduction",
            label: "Deduction",
            amount: deduction,
            color: null,
            testId: "bar-deduction",
          },
        ]
      : []),
    ...(simResult.buckets ?? [])
      .map((bucket, index) => ({
        key: `rate-${bucket.rate_pct}`,
        label: `${bucket.rate_pct}%`,
        amount: bucket.in_bucket,
        color: bracketColor(index),
        testId: `bar-segment-${bucket.rate_pct}`,
      }))
      .filter((segment) => segment.amount > 0),
  ];

  return (
    <div className="bar-wrap">
      {header}
      <div
        className="stack"
        role="img"
        aria-label="Stacked bar showing income distributed across the standard deduction and tax brackets"
      >
        {segments.map((segment) => {
          const percent = (segment.amount / total) * 100;
          return (
            <div
              key={segment.key}
              data-testid={segment.testId}
              className={segment.color ? undefined : "seg-ded"}
              style={{ width: `${percent}%`, background: segment.color ?? undefined }}
              title={`${segment.label}: ${formatCurrency(segment.amount)}`}
            >
              {percent >= 9 ? segment.label : null}
            </div>
          );
        })}
      </div>
      <div className="legend num">
        {segments.map((segment) => (
          <span key={segment.key}>
            <span className="sw" style={{ background: segment.color ?? "#cbd5e1" }} />
            {segment.label} <b style={{ color: "#0F172A" }}>{formatCurrency(segment.amount)}</b>
          </span>
        ))}
      </div>
    </div>
  );
}

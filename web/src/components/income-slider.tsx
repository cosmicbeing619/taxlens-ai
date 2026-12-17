"use client";

import type { CSSProperties } from "react";
import { MAX_INCOME } from "@/lib/constants";
import { formatCurrency } from "@/lib/format";

export interface IncomeSliderProps {
  value: number;
  onChange: (value: number) => void;
  disabled?: boolean;
}

const TICKS = [0, 125_000, 250_000, 375_000, 500_000];

/** The 0-500,000 gross-income slider, clamped by its own attributes. */
export function IncomeSlider({ value, onChange, disabled = false }: IncomeSliderProps) {
  const fill = `${(Math.min(value, MAX_INCOME) / MAX_INCOME) * 100}%`;
  return (
    <div>
      <label htmlFor="income-slider" className="sr-only">
        Gross annual income in dollars
      </label>
      <input
        id="income-slider"
        data-testid="income-slider"
        className="slider"
        type="range"
        min={0}
        max={MAX_INCOME}
        step={1000}
        value={value}
        disabled={disabled}
        aria-valuetext={formatCurrency(value)}
        style={{ "--fill": fill } as CSSProperties}
        onChange={(event) => onChange(Number(event.target.value))}
      />
      <div className="scale num" aria-hidden="true">
        {TICKS.map((tick) => (
          <span key={tick}>{tick === 0 ? "$0" : `$${tick / 1000}k`}</span>
        ))}
      </div>
    </div>
  );
}

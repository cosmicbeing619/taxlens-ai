"use client";

import { INCOME_PRESETS } from "@/lib/constants";
import { formatCompactCurrency } from "@/lib/format";

export interface PresetChipsProps {
  value: number;
  onPick: (value: number) => void;
  presets?: readonly number[];
  disabled?: boolean;
}

/** Quick-pick income chips; the active one is pressed. */
export function PresetChips({
  value,
  onPick,
  presets = INCOME_PRESETS,
  disabled = false,
}: PresetChipsProps) {
  return (
    <div className="chips" role="group" aria-label="Quick-select income">
      {presets.map((preset) => (
        <button
          key={preset}
          type="button"
          className="chip num"
          aria-pressed={preset === value}
          data-testid={`preset-${preset}`}
          disabled={disabled}
          onClick={() => onPick(preset)}
        >
          {formatCompactCurrency(preset)}
        </button>
      ))}
    </div>
  );
}

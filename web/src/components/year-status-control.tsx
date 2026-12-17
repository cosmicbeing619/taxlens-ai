"use client";

export interface SegmentedOption<T extends string> {
  value: T;
  label: string;
  blue?: boolean;
}

export interface YearStatusControlProps<T extends string> {
  label: string;
  options: ReadonlyArray<SegmentedOption<T>>;
  value: T;
  onChange: (value: T) => void;
}

/** One labelled segmented control (tax year or filing status). */
export function YearStatusControl<T extends string>({
  label,
  options,
  value,
  onChange,
}: YearStatusControlProps<T>) {
  return (
    <div className="seg" role="group" aria-label={label}>
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={option.value === value}
          className={option.blue ? "blue" : undefined}
          onClick={() => onChange(option.value)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

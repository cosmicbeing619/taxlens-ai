import type { FilingStatus } from "@/lib/api";

/** Which year pair the workspace shows. */
export type YearMode = "uploaded" | "prior" | "compare";

const FILING_STATUS_LABELS: Record<FilingStatus, string> = {
  single: "Single",
  married_joint: "Married Joint",
  married_separate: "Married Separate",
  head_of_household: "Head of Household",
};

const YEAR_MODE_LABELS: Record<YearMode, string> = {
  uploaded: "Uploaded Year",
  prior: "Prior Year",
  compare: "Compare YoY",
};

export const FILING_STATUS_OPTIONS: ReadonlyArray<{ value: FilingStatus; label: string }> = [
  { value: "single", label: FILING_STATUS_LABELS.single },
  { value: "married_joint", label: FILING_STATUS_LABELS.married_joint },
  { value: "married_separate", label: FILING_STATUS_LABELS.married_separate },
  { value: "head_of_household", label: FILING_STATUS_LABELS.head_of_household },
];

export const YEAR_MODE_OPTIONS: ReadonlyArray<{
  value: YearMode;
  label: string;
  blue?: boolean;
}> = [
  { value: "uploaded", label: YEAR_MODE_LABELS.uploaded },
  { value: "prior", label: YEAR_MODE_LABELS.prior },
  { value: "compare", label: YEAR_MODE_LABELS.compare, blue: true },
];

export function filingStatusLabel(status: FilingStatus): string {
  return FILING_STATUS_LABELS[status];
}

export function yearModeLabel(mode: YearMode): string {
  return YEAR_MODE_LABELS[mode];
}

/** The mockup's per-bracket colors, reused by the bar, table dots and legend. */
export const BRACKET_COLORS = [
  "#38bdf8",
  "#2563eb",
  "#7c3aed",
  "#db2777",
  "#ea580c",
  "#dc2626",
  "#7f1d1d",
] as const;

export function bracketColor(index: number): string {
  return BRACKET_COLORS[index % BRACKET_COLORS.length];
}

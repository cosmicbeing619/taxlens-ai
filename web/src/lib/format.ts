const wholeDollars = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });
const centDollars = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

function toFinite(value: number | null | undefined): number {
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

/** `$120,000` for whole amounts, `$17,760.50` when cents are present. */
export function formatCurrency(value: number | null | undefined): string {
  const amount = Math.round(toFinite(value) * 100) / 100;
  const sign = amount < 0 ? "-" : "";
  const body = Number.isInteger(amount)
    ? wholeDollars.format(Math.abs(amount))
    : centDollars.format(Math.abs(amount));
  return `${sign}$${body}`;
}

/** `14.8%`; `digits` controls the decimals (the API sends cents). */
export function formatPercent(value: number | null | undefined, digits = 1): string {
  return `${toFinite(value).toFixed(digits)}%`;
}

/** `+$325` / `-$325`: a threshold or tax delta, sign always shown. */
export function formatSignedCurrency(value: number | null | undefined): string {
  const amount = toFinite(value);
  const sign = amount < 0 ? "-" : "+";
  return `${sign}${formatCurrency(Math.abs(amount))}`;
}

/** `$125k` for axis labels, plain dollars below a thousand. */
export function formatCompactCurrency(value: number | null | undefined): string {
  const amount = toFinite(value);
  if (Math.abs(amount) >= 1000) {
    return `${amount < 0 ? "-" : ""}$${Math.round(Math.abs(amount) / 1000)}k`;
  }
  return formatCurrency(amount);
}

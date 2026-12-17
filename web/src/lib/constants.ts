/** Slider bounds and quick picks (Contract 2 caps income at 500,000). */
export const MAX_INCOME = 500_000;
export const INCOME_PRESETS = [65_000, 120_000, 210_000, 350_000] as const;

/** Client-side upload guard; the server stays authoritative (413/409/429). */
export const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;

export const SUGGESTED_PROMPTS = [
  "What if I earn $210,000?",
  "Explain my marginal vs effective rate",
  "How much do I save vs prior year?",
] as const;

import type { ReactNode } from "react";

export type BadgeTone = "neutral" | "positive" | "amber" | "brand";

const TONE_CLASS: Record<BadgeTone, string> = {
  neutral: "",
  positive: "badge-positive",
  amber: "badge-amber",
  brand: "badge-brand",
};

export interface BadgeProps {
  tone?: BadgeTone;
  className?: string;
  title?: string;
  children: ReactNode;
}

/** A small status pill (verified, partial extraction, document count). */
export function Badge({ tone = "neutral", className, title, children }: BadgeProps) {
  const classes = ["badge", TONE_CLASS[tone], className].filter(Boolean).join(" ");
  return (
    <span className={classes} title={title}>
      {children}
    </span>
  );
}

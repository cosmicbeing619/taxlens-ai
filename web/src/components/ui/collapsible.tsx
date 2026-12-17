"use client";

import { useId, useState, type ReactNode } from "react";

export interface CollapsibleProps {
  /** The always-visible trigger content. */
  summary: ReactNode;
  children: ReactNode;
  defaultOpen?: boolean;
  className?: string;
  buttonClassName?: string;
}

/** A disclosure with the ARIA wiring axe expects (expanded + controls). */
export function Collapsible({
  summary,
  children,
  defaultOpen = false,
  className,
  buttonClassName,
}: CollapsibleProps) {
  const [open, setOpen] = useState(defaultOpen);
  const contentId = useId();
  return (
    <div className={["collapsible", open ? "open" : "", className].filter(Boolean).join(" ")}>
      <button
        type="button"
        aria-expanded={open}
        aria-controls={contentId}
        className={buttonClassName}
        onClick={() => setOpen((value) => !value)}
      >
        {summary}
        <span className="chev" aria-hidden="true">
          {open ? "^" : "v"}
        </span>
      </button>
      <div id={contentId} hidden={!open}>
        {children}
      </div>
    </div>
  );
}

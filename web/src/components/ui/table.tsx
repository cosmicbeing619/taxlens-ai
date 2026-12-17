import type { ReactNode } from "react";

export interface TableProps {
  /** The accessible name of the table. */
  label: string;
  className?: string;
  children: ReactNode;
}

/** The slab table's scroll wrapper; semantics stay on the native table. */
export function Table({ label, className, children }: TableProps) {
  return (
    <div className="table-scroll">
      <table aria-label={label} className={className}>
        {children}
      </table>
    </div>
  );
}

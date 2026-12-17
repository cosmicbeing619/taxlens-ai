import type { InputHTMLAttributes } from "react";

export type InputProps = InputHTMLAttributes<HTMLInputElement>;

/** A standalone text input; inside `.input-row` the wrapper keeps the border. */
export function Input({ className, ...rest }: InputProps) {
  return <input className={["text-input", className].filter(Boolean).join(" ")} {...rest} />;
}

"use client";

import { useState, type FormEvent } from "react";
import { Input } from "./ui/input";

export interface ChatComposerProps {
  onSubmit: (text: string) => void;
  disabled?: boolean;
  pending?: boolean;
  maxLength?: number;
}

/** The chat input; Enter submits, empty or over-limit text does not. */
export function ChatComposer({
  onSubmit,
  disabled = false,
  pending = false,
  maxLength = 4000,
}: ChatComposerProps) {
  const [text, setText] = useState("");
  const canSend = text.trim().length > 0 && !disabled && !pending;

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (!canSend) {
      return;
    }
    const value = text.trim();
    setText("");
    onSubmit(value);
  }

  return (
    <form className="input-row" onSubmit={handleSubmit} aria-label="Ask the tax copilot">
      <label htmlFor="chat-input" className="sr-only">
        Ask the tax copilot
      </label>
      <Input
        id="chat-input"
        data-testid="chat-input"
        className="composer-input"
        value={text}
        maxLength={maxLength}
        disabled={disabled}
        placeholder="Ask about brackets, deductions, YoY changes..."
        autoComplete="off"
        onChange={(event) => setText(event.target.value)}
      />
      <button
        type="submit"
        className="send"
        aria-label="Send message"
        data-testid="chat-send"
        disabled={!canSend}
      >
        <span aria-hidden="true">-&gt;</span>
      </button>
    </form>
  );
}

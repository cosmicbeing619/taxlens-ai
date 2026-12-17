"use client";

import { SUGGESTED_PROMPTS } from "@/lib/constants";

export interface SuggestedPromptsProps {
  onPick: (prompt: string) => void;
  disabled?: boolean;
  prompts?: readonly string[];
}

/** One-tap example questions. */
export function SuggestedPrompts({
  onPick,
  disabled = false,
  prompts = SUGGESTED_PROMPTS,
}: SuggestedPromptsProps) {
  return (
    <div className="suggest" role="group" aria-label="Prompt suggestions">
      {prompts.map((prompt) => (
        <button
          key={prompt}
          type="button"
          data-testid="prompt-suggestion"
          disabled={disabled}
          onClick={() => onPick(prompt)}
        >
          {prompt}
        </button>
      ))}
    </div>
  );
}

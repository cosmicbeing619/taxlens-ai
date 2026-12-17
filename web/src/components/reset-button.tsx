"use client";

import { Button } from "./ui/button";

export interface ResetButtonProps {
  onReset: () => void;
}

/** Returns the copilot to its seeded conversation. */
export function ResetButton({ onReset }: ResetButtonProps) {
  return (
    <Button
      size="sm"
      onClick={onReset}
      title="Reset conversation"
      data-testid="chat-reset"
      style={{ marginLeft: "auto" }}
    >
      Reset
    </Button>
  );
}

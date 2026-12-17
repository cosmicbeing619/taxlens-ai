"use client";

import type { ChatMessage } from "@/hooks/use-chat";
import { ChatComposer } from "./chat-composer";
import { MessageFeed } from "./message-feed";
import { ResetButton } from "./reset-button";
import { SuggestedPrompts } from "./suggested-prompts";
import type { CitationTarget } from "./citation-pill";

export interface CopilotDockProps {
  messages: ChatMessage[];
  pending: boolean;
  documentCount: number;
  disabled?: boolean;
  onSend: (text: string) => void;
  onReset: () => void;
  onCite: (target: CitationTarget) => void;
}

/** The right-hand copilot: header, feed, suggestions and composer. */
export function CopilotDock({
  messages,
  pending,
  documentCount,
  disabled = false,
  onSend,
  onReset,
  onCite,
}: CopilotDockProps) {
  return (
    <>
      <div className="chat-head">
        <div className="chat-avatar" aria-hidden="true">
          AI
        </div>
        <div style={{ minWidth: 0 }}>
          <div className="chat-title">Grounded Tax Copilot</div>
          <span className="live-badge">
            <span className="live-dot" aria-hidden="true" />
            Calculator tool active - {documentCount} docs indexed
          </span>
        </div>
        <ResetButton onReset={onReset} />
      </div>

      <MessageFeed messages={messages} onCite={onCite} />

      <div className="chat-foot">
        <SuggestedPrompts onPick={onSend} disabled={disabled || pending} />
        <ChatComposer onSubmit={onSend} disabled={disabled} pending={pending} />
        <div className="chat-disclaimer">
          Answers are grounded in indexed docs - the calculator tool verifies every number
        </div>
      </div>
    </>
  );
}

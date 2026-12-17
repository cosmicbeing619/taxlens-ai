"use client";

import { memo } from "react";
import type { ChatMessage } from "@/hooks/use-chat";
import { CitationPill, type CitationTarget } from "./citation-pill";
import { ToolCallTrace } from "./tool-call-trace";

export interface MessageBubbleProps {
  message: ChatMessage;
  onCite: (target: CitationTarget) => void;
}

/** One chat turn: tool traces, text (or typing dots) and citation pills. */
export const MessageBubble = memo(function MessageBubble({ message, onCite }: MessageBubbleProps) {
  const isUser = message.role === "user";
  return (
    <div className={`msg ${isUser ? "user" : "ai"}`}>
      <div className={`avatar ${isUser ? "me" : "ai"}`} aria-hidden="true">
        {isUser ? "ME" : "AI"}
      </div>
      <div className="bubble" data-testid={`message-${message.role}`}>
        {(message.toolCalls ?? []).map((call, index) => (
          <ToolCallTrace key={`${call.name}-${index}`} call={call} />
        ))}
        {message.pending ? (
          <span className="typing" aria-label="Copilot is thinking" data-testid="typing-indicator">
            <i />
            <i />
            <i />
          </span>
        ) : (
          <p data-testid={message.tone === "error" ? "message-error" : undefined}>{message.text}</p>
        )}
        {(message.citations ?? []).length > 0 ? (
          <div className="cites">
            {message.citations?.map((citation, index) => (
              <CitationPill
                key={`${citation.doc_year}-${citation.page}-${index}`}
                citation={citation}
                onCite={onCite}
              />
            ))}
          </div>
        ) : null}
      </div>
    </div>
  );
});

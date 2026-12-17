"use client";

import type { ChatMessage } from "@/hooks/use-chat";
import type { CitationTarget } from "./citation-pill";
import { MessageBubble } from "./message-bubble";

export interface MessageFeedProps {
  messages: ChatMessage[];
  onCite: (target: CitationTarget) => void;
}

/** The scrollable conversation; keyed bubbles keep earlier turns stable. */
export function MessageFeed({ messages, onCite }: MessageFeedProps) {
  return (
    <div
      className="msgs chat-scroll"
      aria-live="polite"
      aria-label="Conversation"
      data-testid="message-feed"
    >
      {messages.map((message) => (
        <MessageBubble key={message.id} message={message} onCite={onCite} />
      ))}
    </div>
  );
}

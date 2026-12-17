"use client";

import { useCallback, useState } from "react";
import {
  apiClient,
  describeError,
  isCancelled,
  type ChatCitation,
  type ChatToolCall,
  type FilingStatus,
  type HistoryItem,
} from "@/lib/api";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  citations?: ChatCitation[];
  toolCalls?: ChatToolCall[];
  pending?: boolean;
  tone?: "normal" | "error";
}

/** Reset returns the dock to this conversation. */
export const SEEDED_MESSAGES: ChatMessage[] = [
  {
    id: "seed-welcome",
    role: "assistant",
    text: "Hi - I am your grounded tax copilot. Ask about a bracket, your deduction, or how this year compares with the last one. I cite the source row for every claim and run the calculator for every number.",
  },
];

let messageCounter = 0;

function nextId(prefix: string): string {
  messageCounter += 1;
  return `${prefix}-${messageCounter}`;
}

/** Current workspace selections, sent with each question so implicit
 * questions ("What if I earn $210,000?") can be calculated. */
export interface ChatContext {
  filingStatus?: FilingStatus;
  taxYear?: number;
  income?: number;
}

export interface ChatController {
  messages: ChatMessage[];
  pending: boolean;
  send: (text: string, context?: ChatContext) => Promise<void>;
  reset: () => void;
}

/** POST /chat with the last four turns as history; errors land in the feed. */
export function useChat(): ChatController {
  const [messages, setMessages] = useState<ChatMessage[]>(SEEDED_MESSAGES);
  const [pending, setPending] = useState(false);

  const send = useCallback(
    async (text: string, context?: ChatContext) => {
      const message = text.trim();
      if (!message || pending) {
        return;
      }
      const history: HistoryItem[] = messages.slice(-4).map((item) => ({
        role: item.role,
        content: item.text,
      }));
      const userMessage: ChatMessage = { id: nextId("user"), role: "user", text: message };
      const placeholderId = nextId("assistant");
      setMessages((current) => [
        ...current,
        userMessage,
        { id: placeholderId, role: "assistant", text: "", pending: true },
      ]);
      setPending(true);
      try {
        const response = await apiClient.chat({
          message,
          history,
          filing_status: context?.filingStatus,
          tax_year: context?.taxYear,
          income: context?.income,
        });
        setMessages((current) =>
          current.map((item) =>
            item.id === placeholderId
              ? {
                  id: placeholderId,
                  role: "assistant",
                  text: response.answer,
                  citations: response.citations ?? [],
                  toolCalls: response.tool_calls ?? [],
                }
              : item,
          ),
        );
      } catch (reason) {
        if (isCancelled(reason)) {
          setMessages((current) => current.filter((item) => item.id !== placeholderId));
          return;
        }
        setMessages((current) =>
          current.map((item) =>
            item.id === placeholderId
              ? {
                  id: placeholderId,
                  role: "assistant",
                  text: describeError(reason),
                  tone: "error",
                }
              : item,
          ),
        );
      } finally {
        setPending(false);
      }
    },
    [messages, pending],
  );

  const reset = useCallback(() => {
    setMessages(SEEDED_MESSAGES);
    setPending(false);
  }, []);

  return { messages, pending, send, reset };
}

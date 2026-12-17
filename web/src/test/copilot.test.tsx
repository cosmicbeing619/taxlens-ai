import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { CopilotDock } from "@/components/copilot-dock";
import type { CitationTarget } from "@/components/citation-pill";
import { MessageBubble } from "@/components/message-bubble";
import { useChat } from "@/hooks/use-chat";
import { happyRoutes, installFetch, jsonResponse, sampleChat } from "./setup";

function Harness({
  disabled = false,
  onCite = () => undefined,
}: {
  disabled?: boolean;
  onCite?: (target: CitationTarget) => void;
}) {
  const chat = useChat();
  return (
    <CopilotDock
      messages={chat.messages}
      pending={chat.pending}
      documentCount={2}
      disabled={disabled}
      onSend={(text) => void chat.send(text)}
      onReset={chat.reset}
      onCite={onCite}
    />
  );
}

async function sendMessage(text: string): Promise<void> {
  const user = userEvent.setup();
  await user.type(screen.getByTestId("chat-input"), text);
  await user.click(screen.getByTestId("chat-send"));
}

describe("CopilotDock", () => {
  it("sends a message and renders the answer with its tool trace and citation", async () => {
    installFetch(happyRoutes());
    render(<Harness />);
    await sendMessage("What is my tax?");
    expect(await screen.findByText(sampleChat.answer)).toBeInTheDocument();
    expect(screen.getByTestId("citation-pill")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Tool call: calculate_tax/ })).toBeInTheDocument();
  });

  it("expands the tool trace to the raw JSON", async () => {
    installFetch(happyRoutes());
    const user = userEvent.setup();
    render(<Harness />);
    await sendMessage("What is my tax?");
    const toggle = await screen.findByRole("button", { name: /Tool call: calculate_tax/ });
    const json = screen.getByTestId("tool-call-json");
    expect(json).not.toBeVisible();
    await user.click(toggle);
    expect(json).toBeVisible();
    expect(json).toHaveTextContent('"tax": 17760');
  });

  it("hands a citation click to the workspace", async () => {
    installFetch(happyRoutes());
    const onCite = vi.fn();
    const user = userEvent.setup();
    render(<Harness onCite={onCite} />);
    await sendMessage("What is my tax?");
    await user.click(await screen.findByTestId("citation-pill"));
    expect(onCite).toHaveBeenCalledWith({ targetRow: "br-22", page: 4, docYear: 2025 });
  });

  it("falls back to the page when a citation has no target row", async () => {
    const onCite = vi.fn();
    const user = userEvent.setup();
    render(
      <MessageBubble
        message={{
          id: "m1",
          role: "assistant",
          text: "See the source.",
          citations: [{ doc_year: 2025, page: 7 }],
        }}
        onCite={onCite}
      />,
    );
    const pill = screen.getByTestId("citation-pill");
    expect(pill).toHaveAccessibleName(/page 7/);
    await user.click(pill);
    expect(onCite).toHaveBeenCalledWith({ targetRow: null, page: 7, docYear: 2025 });
  });

  it("renders an unanswerable reply with no pills and a usable input", async () => {
    installFetch(
      happyRoutes({
        "POST /chat": () =>
          jsonResponse(200, {
            answer: "The information is not present in the provided records.",
            citations: [],
            tool_calls: [],
          }),
      }),
    );
    render(<Harness />);
    await sendMessage("What about state tax?");
    expect(await screen.findByText(/not present in the provided records/)).toBeInTheDocument();
    expect(screen.queryByTestId("citation-pill")).not.toBeInTheDocument();
    expect(screen.getByTestId("chat-input")).toBeEnabled();
  });

  it("shows a 503 in the feed with the Ollama hint and keeps the input usable", async () => {
    installFetch(
      happyRoutes({
        "POST /chat": () =>
          jsonResponse(503, {
            code: "MODEL_UNAVAILABLE",
            message: "The model server is unavailable.",
          }),
      }),
    );
    render(<Harness />);
    await sendMessage("hello?");
    const error = await screen.findByTestId("message-error");
    expect(error).toHaveTextContent("The model server is unavailable.");
    expect(error).toHaveTextContent("Start Ollama and retry.");
    expect(screen.getByTestId("chat-input")).toBeEnabled();
  });

  it("resets to the seeded conversation", async () => {
    installFetch(happyRoutes());
    const user = userEvent.setup();
    render(<Harness />);
    await sendMessage("What is my tax?");
    await screen.findByText(sampleChat.answer);
    await user.click(screen.getByTestId("chat-reset"));
    expect(screen.queryByText(sampleChat.answer)).not.toBeInTheDocument();
    expect(screen.queryByText("What is my tax?")).not.toBeInTheDocument();
    expect(screen.getAllByTestId("message-assistant")).toHaveLength(1);
  });

  it("disables the composer and suggestions when no documents are loaded", () => {
    render(<Harness disabled />);
    expect(screen.getByTestId("chat-input")).toBeDisabled();
    for (const button of screen.getAllByTestId("prompt-suggestion")) {
      expect(button).toBeDisabled();
    }
  });

  it("submits with Enter, sends the recent history and refuses empty text", async () => {
    const fetchMock = installFetch(happyRoutes());
    const user = userEvent.setup();
    render(<Harness />);
    const input = screen.getByTestId("chat-input");
    await user.type(input, "hello{Enter}");
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
    const init = fetchMock.mock.calls[0]?.[1];
    const body = JSON.parse(String(init?.body)) as {
      message: string;
      history: Array<{ role: string; content: string }>;
    };
    expect(body.message).toBe("hello");
    expect(body.history.length).toBeLessThanOrEqual(4);
    await user.type(input, "{Enter}");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("shows a typing indicator until the answer arrives", async () => {
    let release: (() => void) | undefined;
    installFetch(
      happyRoutes({
        "POST /chat": () =>
          new Promise((resolve) => {
            release = () => resolve(jsonResponse(200, sampleChat));
          }),
      }),
    );
    render(<Harness />);
    await sendMessage("What is my tax?");
    expect(await screen.findByTestId("typing-indicator")).toBeInTheDocument();
    release?.();
    expect(await screen.findByText(sampleChat.answer)).toBeInTheDocument();
  });
});

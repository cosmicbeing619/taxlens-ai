"use client";

import type { ChatToolCall } from "@/lib/api";
import { Collapsible } from "./ui/collapsible";

export interface ToolCallTraceProps {
  call: ChatToolCall;
}

/** One tool invocation, collapsed by default; JSON renders inside a `pre`. */
export function ToolCallTrace({ call }: ToolCallTraceProps) {
  return (
    <Collapsible
      className="toolcall"
      summary={
        <>
          <span className="zap" aria-hidden="true">
            *
          </span>
          <span className="mono">Tool call: {call.name}</span>
        </>
      }
    >
      <pre className="mono" data-testid="tool-call-json">
        {JSON.stringify({ arguments: call.args, result: call.result }, null, 2)}
      </pre>
    </Collapsible>
  );
}

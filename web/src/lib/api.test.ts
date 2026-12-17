import { describe, expect, it } from "vitest";
import {
  ApiError,
  RequestCancelledError,
  createApiClient,
  describeError,
  isCancelled,
  isModelUnavailable,
  parseRetryAfter,
  type ChatResponse,
  type FetchLike,
  type FetchResponseLike,
  type SimulateResponse,
} from "./api";

const simResponse: SimulateResponse = {
  tax: 17760,
  effective_rate: 14.8,
  marginal_rate: 22,
  taxable_income: 105000,
  deduction: 15000,
  buckets: [],
};

const chatResponse: ChatResponse = { answer: "Grounded answer.", citations: [], tool_calls: [] };

/** A Response-shaped reply without depending on the jsdom environment. */
export function reply(
  status: number,
  body: unknown,
  headers: Record<string, string> = {},
): FetchResponseLike {
  const map = new Map(Object.entries(headers).map(([key, value]) => [key.toLowerCase(), value]));
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: { get: (name: string) => map.get(name.toLowerCase()) ?? null },
    json: async () => body,
  };
}

function deferred(): { promise: Promise<void>; resolve: () => void } {
  let resolve: () => void = () => undefined;
  const promise = new Promise<void>((done) => {
    resolve = () => done();
  });
  return { promise, resolve };
}

describe("SingleFlightQueue through the API client", () => {
  it("serializes calls: only one request runs at a time, in FIFO order", async () => {
    const started: string[] = [];
    const gates: Array<() => void> = [];
    const fetchImpl: FetchLike = async (url) => {
      started.push(url);
      const gate = deferred();
      gates.push(gate.resolve);
      await gate.promise;
      return reply(200, url.includes("/simulate") ? simResponse : chatResponse);
    };
    const client = createApiClient({ fetchImpl });

    const first = client.simulate({ income: 120000, filing_status: "single" });
    const second = client.chat({ message: "and now?" });
    expect(started).toHaveLength(1);

    gates.shift()?.();
    await first;
    expect(started).toHaveLength(2);

    gates.shift()?.();
    await second;
    expect(started[0]).toContain("/simulate");
    expect(started[1]).toContain("/chat");
  });

  it("cancels queued slabs and simulate on a selection change, never chat", async () => {
    const gate = deferred();
    const fetchImpl: FetchLike = async (url) => {
      await gate.promise;
      return reply(200, url.includes("/chat") ? chatResponse : simResponse);
    };
    const client = createApiClient({ fetchImpl });

    const inFlight = client.simulate({ income: 120000, filing_status: "single" });
    const queuedSlabs = client.fetchSlabs();
    const queuedSimulate = client.simulate({ income: 210000, filing_status: "single" });
    const queuedChat = client.chat({ message: "keep me" });

    expect(client.cancelSelectionRequests()).toBe(2);
    await expect(queuedSlabs).rejects.toBeInstanceOf(RequestCancelledError);
    await expect(queuedSimulate).rejects.toBeInstanceOf(RequestCancelledError);

    gate.resolve();
    await inFlight;
    // The chat request survived cancellation and still runs.
    await expect(queuedChat).resolves.toEqual(chatResponse);
  });

  it("waits Retry-After and retries a 429 exactly once", async () => {
    const slept: number[] = [];
    let calls = 0;
    const fetchImpl: FetchLike = async () => {
      calls += 1;
      return calls === 1
        ? reply(429, { code: "TOO_MANY_REQUESTS", message: "busy" }, { "Retry-After": "0.01" })
        : reply(200, simResponse);
    };
    const client = createApiClient({
      fetchImpl,
      sleep: async (milliseconds) => {
        slept.push(milliseconds);
      },
    });

    await expect(client.simulate({ income: 120000, filing_status: "single" })).resolves.toEqual(
      simResponse,
    );
    expect(calls).toBe(2);
    expect(slept).toEqual([10]);
  });

  it("surfaces the 429 when the single retry also fails", async () => {
    let calls = 0;
    const fetchImpl: FetchLike = async () => {
      calls += 1;
      return reply(429, { code: "TOO_MANY_REQUESTS", message: "Another request is in flight." });
    };
    const client = createApiClient({ fetchImpl, sleep: async () => undefined });

    await expect(client.chat({ message: "hi" })).rejects.toMatchObject({
      status: 429,
      message: "Another request is in flight.",
    });
    expect(calls).toBe(2);
  });

  it("maps the error envelope onto a typed ApiError", async () => {
    const fetchImpl: FetchLike = async () =>
      reply(422, {
        code: "EXTRACTION_REFUSED",
        message: "The document has no tax tables.",
        detail: "no_tables",
      });
    const client = createApiClient({ fetchImpl });

    const file = new File(["%PDF"], "return.pdf", { type: "application/pdf" });
    const error = await client.uploadDocument(file).catch((reason: unknown) => reason);
    expect(error).toBeInstanceOf(ApiError);
    const apiError = error as ApiError;
    expect(apiError.status).toBe(422);
    expect(apiError.code).toBe("EXTRACTION_REFUSED");
    expect(apiError.detail).toBe("no_tables");
    expect(describeError(apiError)).toBe("The document has no tax tables.");
  });

  it("falls back to a readable message when the reply carries no envelope", async () => {
    const unavailable = createApiClient({ fetchImpl: async () => reply(503, "not json") });
    const error = await unavailable.fetchSlabs().catch((reason: unknown) => reason);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).code).toBe("HTTP_503");
    expect(isModelUnavailable(error)).toBe(true);
    expect(describeError(error)).toContain("Start Ollama and retry.");

    const broken = createApiClient({ fetchImpl: async () => reply(500, null) });
    const serverError = await broken.fetchSlabs().catch((reason: unknown) => reason);
    expect((serverError as ApiError).message).toBe("The request failed (HTTP 500).");
  });

  it("contacts only the configured API base", async () => {
    const urls: string[] = [];
    const fetchImpl: FetchLike = async (url) => {
      urls.push(url);
      return reply(200, []);
    };
    const client = createApiClient({ fetchImpl, baseUrl: "http://localhost:8000" });

    await client.fetchSlabs({ taxYear: 2025, filingStatus: "single" });
    expect(urls).toEqual(["http://localhost:8000/slabs?tax_year=2025&filing_status=single"]);
    expect(client.baseUrl).toBe("http://localhost:8000");
  });

  it("uploads a file as multipart form data with no sample field", async () => {
    const bodies: FormData[] = [];
    const urls: string[] = [];
    const fetchImpl: FetchLike = async (url, init) => {
      urls.push(url);
      bodies.push(init?.body as FormData);
      return reply(200, { document_id: "doc-1", confidence: "full", slab_sets: [] });
    };
    const client = createApiClient({ fetchImpl });

    const file = new File(["%PDF"], "return.pdf", { type: "application/pdf" });
    await client.uploadDocument(file);

    expect(urls).toEqual(["http://localhost:8000/documents"]);
    expect(bodies[0]?.get("file")).toBeInstanceOf(File);
    expect(bodies[0]?.get("sample")).toBeNull();
  });

  it("registers and heartbeats a tab session with its tab id", async () => {
    const calls: Array<{ url: string; body: unknown }> = [];
    const fetchImpl: FetchLike = async (url, init) => {
      calls.push({ url, body: init?.body ?? null });
      return reply(200, { status: "ok", pending_wipe: false });
    };
    const client = createApiClient({ fetchImpl, baseUrl: "http://localhost:8000" });

    await expect(client.registerSession("tab-1")).resolves.toEqual({
      status: "ok",
      pending_wipe: false,
    });
    await client.heartbeatSession("tab-1");

    expect(calls).toEqual([
      {
        url: "http://localhost:8000/session/register",
        body: JSON.stringify({ tab_id: "tab-1" }),
      },
      {
        url: "http://localhost:8000/session/heartbeat",
        body: JSON.stringify({ tab_id: "tab-1" }),
      },
    ]);
  });

  it("sends the end-session reset by beacon, bypassing the single-flight queue", async () => {
    const gate = deferred();
    const fetched: string[] = [];
    const beaconCalls: Array<{ url: string; data: BodyInit }> = [];
    const fetchImpl: FetchLike = async (url) => {
      fetched.push(url);
      await gate.promise;
      return reply(200, simResponse);
    };
    const client = createApiClient({
      fetchImpl,
      baseUrl: "http://localhost:8000",
      beaconImpl: (url, data) => {
        beaconCalls.push({ url, data });
        return true;
      },
    });

    // Occupy the single flight slot, then beacon: it must not wait for it.
    const inFlight = client.simulate({ income: 120000, filing_status: "single" });
    expect(client.endSession()).toBe(true);
    expect(beaconCalls).toEqual([{ url: "http://localhost:8000/session/reset", data: "{}" }]);
    expect(fetched).toEqual(["http://localhost:8000/simulate"]);

    gate.resolve();
    await inFlight;
  });

  it("falls back to a keepalive fetch when the beacon is unavailable or refused", async () => {
    const attempts: Array<{ url: string; init?: RequestInit }> = [];
    const fetchImpl: FetchLike = async (url, init) => {
      attempts.push({ url, init });
      return reply(202, { status: "pending", pending_wipe: true });
    };

    const refused = createApiClient({
      fetchImpl,
      baseUrl: "http://localhost:8000",
      beaconImpl: () => false,
    });
    expect(refused.endSession()).toBe(false);

    const unavailable = createApiClient({
      fetchImpl,
      baseUrl: "http://localhost:8000",
      beaconImpl: () => {
        throw new Error("sendBeacon unavailable");
      },
    });
    expect(unavailable.endSession()).toBe(false);

    expect(attempts).toHaveLength(2);
    for (const attempt of attempts) {
      expect(attempt.url).toBe("http://localhost:8000/session/reset");
      expect(attempt.init?.method).toBe("POST");
      expect(attempt.init?.keepalive).toBe(true);
      expect(attempt.init?.body).toBe("{}");
    }
  });

  it("parses Retry-After as seconds, an HTTP date or nothing", () => {
    expect(parseRetryAfter(null)).toBeUndefined();
    expect(parseRetryAfter("2")).toBe(2000);
    expect(parseRetryAfter("garbage")).toBeUndefined();
    expect(parseRetryAfter(new Date(Date.now() + 5000).toUTCString())).toBeGreaterThan(0);
  });

  it("resolves a 204 reply with no body", async () => {
    const client = createApiClient({
      fetchImpl: async () => ({
        ok: true,
        status: 204,
        headers: { get: () => null },
        json: async () => {
          throw new Error("a 204 has no body");
        },
      }),
    });
    await expect(client.fetchSlabs()).resolves.toBeUndefined();
  });

  it("recognizes a cancelled request", async () => {
    const client = createApiClient({
      fetchImpl: async () => {
        await new Promise(() => undefined); // never resolves: the first request stays in flight
        return reply(200, []);
      },
    });
    void client.fetchSlabs();
    const queued = client.fetchSlabs();
    client.cancelSelectionRequests();
    const error = await queued.catch((reason: unknown) => reason);
    expect(isCancelled(error)).toBe(true);
  });
});

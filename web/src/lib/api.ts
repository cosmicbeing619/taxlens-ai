/**
 * The typed API client (Contract 2) and the single-flight request queue.
 *
 * The local API serves one request at a time (429 beyond). Every call here is
 * serialized through one FIFO queue: a selection change cancels queued slab
 * and simulate requests (never chat), a 429 waits Retry-After (or one second)
 * and retries once, and every failure surfaces as a typed ApiError carrying
 * the envelope's message.
 */

import type { components } from "./api-types";

export type FilingStatus = components["schemas"]["FilingStatus"];
export type SlabSet = components["schemas"]["SlabSet"];
export type TaxBracket = components["schemas"]["TaxBracket"];
export type SimulateRequest = components["schemas"]["SimulateRequest"];
export type SimulateResponse = components["schemas"]["SimulateResponse"];
export type ChatRequest = components["schemas"]["ChatRequest"];
export type ChatResponse = components["schemas"]["ChatResponse"];
export type ChatCitation = components["schemas"]["CitationOut"];
export type ChatToolCall = components["schemas"]["ToolCallOut"];
export type DiffResponse = components["schemas"]["DiffResponse"];
export type ExtractionAccepted = components["schemas"]["ExtractionAccepted"];
export type HistoryItem = components["schemas"]["HistoryItem"];
export type SessionStatusResponse = components["schemas"]["SessionStatusResponse"];

/** The one error envelope every endpoint returns. */
export interface ApiErrorEnvelope {
  code: string;
  message: string;
  detail?: string | null;
}

/** The only origin the UI ever contacts (NFR5.1). */
export const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

/** The hint every 503/504 renders next to the envelope's message. */
export const UNAVAILABLE_HINT = "Start Ollama and retry.";

/** A non-2xx reply, already mapped from the envelope. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  /** Kept for logs only: the UI renders `message`, never `detail` (NFR5.7). */
  readonly detail?: string;
  readonly retryAfterMs?: number;

  constructor(
    status: number,
    code: string,
    message: string,
    detail?: string,
    retryAfterMs?: number,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.detail = detail;
    this.retryAfterMs = retryAfterMs;
  }
}

/** A queued request dropped by a selection change; callers ignore it. */
export class RequestCancelledError extends Error {
  constructor() {
    super("The request was cancelled before it started.");
    this.name = "RequestCancelledError";
  }
}

export function isCancelled(error: unknown): error is RequestCancelledError {
  return error instanceof RequestCancelledError;
}

export function isModelUnavailable(error: unknown): error is ApiError {
  return error instanceof ApiError && (error.status === 503 || error.status === 504);
}

/** The one-line message a panel renders for any failure. */
export function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    const unavailable = error.status === 503 || error.status === 504;
    return unavailable ? `${error.message} ${UNAVAILABLE_HINT}` : error.message;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "Something went wrong; retry.";
}

// ---------------------------------------------------------------------------
// Single-flight FIFO queue
// ---------------------------------------------------------------------------

export type RequestKind = "documents" | "slabs" | "simulate" | "chat" | "diff" | "session";

/** The kinds a selection change may cancel; chat is never cancelled. */
export const SELECTION_KINDS: readonly RequestKind[] = ["slabs", "simulate"];

export type Sleep = (milliseconds: number) => Promise<void>;

export const defaultSleep: Sleep = (milliseconds) =>
  new Promise((resolve) => setTimeout(resolve, milliseconds));

interface QueueEntry {
  kind: RequestKind;
  run: () => Promise<unknown>;
  resolve: (value: unknown) => void;
  reject: (reason: unknown) => void;
}

/** At most one request in flight; the rest wait in FIFO order. */
export class SingleFlightQueue {
  private readonly entries: QueueEntry[] = [];
  private running = false;

  constructor(private readonly sleep: Sleep = defaultSleep) {}

  /** How many requests are waiting (the in-flight one is not counted). */
  get pending(): number {
    return this.entries.length;
  }

  get inFlight(): boolean {
    return this.running;
  }

  enqueue<T>(kind: RequestKind, run: () => Promise<T>): Promise<T> {
    return new Promise<T>((resolve, reject) => {
      this.entries.push({
        kind,
        run: run as () => Promise<unknown>,
        resolve: resolve as (value: unknown) => void,
        reject,
      });
      this.drain();
    });
  }

  /** Reject queued (never in-flight) entries of these kinds; returns the count. */
  cancel(kinds: readonly RequestKind[]): number {
    let cancelled = 0;
    for (let index = this.entries.length - 1; index >= 0; index -= 1) {
      const entry = this.entries[index];
      if (entry && kinds.includes(entry.kind)) {
        this.entries.splice(index, 1);
        entry.reject(new RequestCancelledError());
        cancelled += 1;
      }
    }
    return cancelled;
  }

  private drain(): void {
    if (this.running) {
      return;
    }
    const next = this.entries.shift();
    if (!next) {
      return;
    }
    this.running = true;
    next
      .run()
      .then(next.resolve, next.reject)
      .finally(() => {
        this.running = false;
        this.drain();
      });
  }
}

// ---------------------------------------------------------------------------
// Error mapping
// ---------------------------------------------------------------------------

/** What the client needs from a fetch reply (Response satisfies it). */
export interface FetchResponseLike {
  ok: boolean;
  status: number;
  headers: { get(name: string): string | null };
  json(): Promise<unknown>;
}

export type FetchLike = (input: string, init?: RequestInit) => Promise<FetchResponseLike>;

export function parseRetryAfter(header: string | null): number | undefined {
  if (!header) {
    return undefined;
  }
  const seconds = Number(header);
  if (Number.isFinite(seconds) && seconds >= 0) {
    return seconds * 1000;
  }
  const timestamp = Date.parse(header);
  if (Number.isFinite(timestamp)) {
    return Math.max(0, timestamp - Date.now());
  }
  return undefined;
}

function readEnvelope(body: unknown): ApiErrorEnvelope | null {
  if (typeof body !== "object" || body === null) {
    return null;
  }
  const record = body as Record<string, unknown>;
  if (typeof record.message !== "string") {
    return null;
  }
  return {
    code: typeof record.code === "string" ? record.code : "UNKNOWN",
    message: record.message,
    detail: typeof record.detail === "string" ? record.detail : null,
  };
}

/** A readable fallback when the reply carries no envelope. */
export function statusMessage(status: number): string {
  if (status === 503 || status === 504) {
    return `The local model is unavailable. ${UNAVAILABLE_HINT}`;
  }
  if (status === 429) {
    return "The API is busy with another request; retry shortly.";
  }
  if (status === 409) {
    return "That tax year is already uploaded; choose a different year's PDF.";
  }
  if (status === 413) {
    return "The file is too large; upload a smaller PDF.";
  }
  if (status === 422) {
    return "The request was refused; check the document and retry.";
  }
  return `The request failed (HTTP ${status}).`;
}

export async function toApiError(response: FetchResponseLike): Promise<ApiError> {
  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }
  const envelope = readEnvelope(body);
  return new ApiError(
    response.status,
    envelope?.code ?? `HTTP_${response.status}`,
    envelope?.message ?? statusMessage(response.status),
    envelope?.detail ?? undefined,
    parseRetryAfter(response.headers.get("Retry-After")),
  );
}

// ---------------------------------------------------------------------------
// The client
// ---------------------------------------------------------------------------

export type BeaconLike = (url: string, data: BodyInit) => boolean;

export interface ApiClientOptions {
  baseUrl?: string;
  queue?: SingleFlightQueue;
  sleep?: Sleep;
  fetchImpl?: FetchLike;
  /** Transport for the end-session beacon; defaults to `navigator.sendBeacon`. */
  beaconImpl?: BeaconLike;
}

export interface SlabsQuery {
  taxYear?: number;
  filingStatus?: FilingStatus;
}

export interface DiffQuery {
  priorYear: number;
  uploadedYear: number;
  filingStatus: FilingStatus;
}

export interface ApiClient {
  readonly baseUrl: string;
  readonly queue: SingleFlightQueue;
  uploadDocument(file: File): Promise<ExtractionAccepted>;
  fetchSlabs(query?: SlabsQuery): Promise<SlabSet[]>;
  simulate(request: SimulateRequest): Promise<SimulateResponse>;
  chat(request: ChatRequest): Promise<ChatResponse>;
  diff(query: DiffQuery): Promise<DiffResponse>;
  /** Register a tab so a pending server wipe is cancelled (ADR-002). */
  registerSession(tabId?: string): Promise<SessionStatusResponse>;
  /** Heartbeat an already-registered tab; also cancels a pending wipe. */
  heartbeatSession(tabId?: string): Promise<SessionStatusResponse>;
  /**
   * Send the end-session reset for a closing last tab. Deliberately bypasses
   * the single-flight queue: a dying page cannot wait for queued work. Tries
   * `navigator.sendBeacon` first and falls back to a keepalive fetch.
   * Returns true only when the beacon transport accepted the payload.
   */
  endSession(): boolean;
  /** Cancel queued slab/simulate requests after a selection change. */
  cancelSelectionRequests(): number;
}

const JSON_HEADERS = { "Content-Type": "application/json" };

function jsonInit(method: string, body: unknown): RequestInit {
  return { method, headers: JSON_HEADERS, body: JSON.stringify(body) };
}

export function createApiClient(options: ApiClientOptions = {}): ApiClient {
  const baseUrl = (options.baseUrl ?? API_BASE).replace(/\/$/, "");
  const sleep = options.sleep ?? defaultSleep;
  const queue = options.queue ?? new SingleFlightQueue(sleep);
  const doFetch: FetchLike = options.fetchImpl ?? ((input, init) => fetch(input, init));
  const sendBeacon: BeaconLike | undefined =
    options.beaconImpl ??
    (typeof navigator !== "undefined" && typeof navigator.sendBeacon === "function"
      ? (url, data) => navigator.sendBeacon(url, data)
      : undefined);

  async function attempt<T>(path: string, init?: RequestInit): Promise<T> {
    const response = await doFetch(`${baseUrl}${path}`, init);
    if (!response.ok) {
      throw await toApiError(response);
    }
    if (response.status === 204) {
      return undefined as T;
    }
    return (await response.json()) as T;
  }

  async function request<T>(kind: RequestKind, path: string, init?: RequestInit): Promise<T> {
    return queue.enqueue(kind, async () => {
      try {
        return await attempt<T>(path, init);
      } catch (error) {
        // One retry after a 429, still holding the single slot.
        if (error instanceof ApiError && error.status === 429) {
          await sleep(error.retryAfterMs ?? 1000);
          return attempt<T>(path, init);
        }
        throw error;
      }
    });
  }

  function documentBody(file: File): FormData {
    const body = new FormData();
    body.append("file", file);
    return body;
  }

  return {
    baseUrl,
    queue,
    uploadDocument(file: File): Promise<ExtractionAccepted> {
      return request("documents", "/documents", { method: "POST", body: documentBody(file) });
    },
    fetchSlabs(query: SlabsQuery = {}): Promise<SlabSet[]> {
      const params = new URLSearchParams();
      if (query.taxYear !== undefined) {
        params.set("tax_year", String(query.taxYear));
      }
      if (query.filingStatus) {
        params.set("filing_status", query.filingStatus);
      }
      const search = params.toString();
      return request("slabs", `/slabs${search ? `?${search}` : ""}`);
    },
    simulate(body: SimulateRequest): Promise<SimulateResponse> {
      return request("simulate", "/simulate", jsonInit("POST", body));
    },
    chat(body: ChatRequest): Promise<ChatResponse> {
      return request("chat", "/chat", jsonInit("POST", body));
    },
    diff(query: DiffQuery): Promise<DiffResponse> {
      const params = new URLSearchParams({
        prior_year: String(query.priorYear),
        uploaded_year: String(query.uploadedYear),
        filing_status: query.filingStatus,
      });
      return request("diff", `/diff?${params.toString()}`);
    },
    registerSession(tabId?: string): Promise<SessionStatusResponse> {
      return request("session", "/session/register", jsonInit("POST", { tab_id: tabId ?? null }));
    },
    heartbeatSession(tabId?: string): Promise<SessionStatusResponse> {
      return request("session", "/session/heartbeat", jsonInit("POST", { tab_id: tabId ?? null }));
    },
    endSession(): boolean {
      const url = `${baseUrl}/session/reset`;
      try {
        if (sendBeacon?.(url, "{}")) {
          return true;
        }
      } catch {
        // Fall through to the keepalive fetch below.
      }
      try {
        void doFetch(url, {
          method: "POST",
          headers: JSON_HEADERS,
          body: "{}",
          keepalive: true,
        }).catch(() => undefined);
      } catch {
        return false;
      }
      return false;
    },
    cancelSelectionRequests(): number {
      return queue.cancel(SELECTION_KINDS);
    },
  };
}

/** The process-wide client the components use. */
export const apiClient = createApiClient();

import "@testing-library/jest-dom/vitest";
import { cleanup, render, type RenderResult } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, vi, type Mock } from "vitest";
import { WorkspaceShell } from "@/components/workspace-shell";
import type {
  ChatResponse,
  DiffResponse,
  ExtractionAccepted,
  FetchResponseLike,
  SimulateResponse,
  SlabSet,
} from "@/lib/api";

// jsdom implements neither of these browser APIs; components rely on both.
if (!window.matchMedia) {
  window.matchMedia = (query: string): MediaQueryList =>
    ({
      matches: false,
      media: query,
      onchange: null,
      addListener: () => undefined,
      removeListener: () => undefined,
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
      dispatchEvent: () => false,
    }) as MediaQueryList;
}

if (!Element.prototype.scrollIntoView) {
  Element.prototype.scrollIntoView = () => undefined;
}

// axe probes canvas support; jsdom's stub logs "Not implemented" otherwise.
HTMLCanvasElement.prototype.getContext = (() =>
  null) as typeof HTMLCanvasElement.prototype.getContext;

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

// ---------------------------------------------------------------------------
// Canned Contract 2 data
// ---------------------------------------------------------------------------

/** A small slab set for TY 2025 single, consistent with `sampleSim`. */
export const sampleSlabs: SlabSet[] = [
  {
    slab_set_id: "slab-2025-single",
    tax_year: 2025,
    filing_status: "single",
    currency: "USD",
    document_id: "doc-1",
    standard_deduction: 15000,
    deduction_source_page: 4,
    brackets: [
      {
        bracket_id: "br-10",
        rate_pct: 10,
        min_income: 0,
        max_income: 12000,
        source_page: 4,
        source_table_id: "tbl-1",
      },
      {
        bracket_id: "br-12",
        rate_pct: 12,
        min_income: 12000,
        max_income: 51000,
        source_page: 4,
        source_table_id: "tbl-1",
      },
      {
        bracket_id: "br-22",
        rate_pct: 22,
        min_income: 51000,
        max_income: 115000,
        source_page: 4,
        source_table_id: "tbl-1",
      },
    ],
  },
];

/** The mockup's $120,000 figures: $17,760 tax, 14.8% effective, 22% marginal. */
export const sampleSim: SimulateResponse = {
  tax: 17760,
  effective_rate: 14.8,
  marginal_rate: 22,
  taxable_income: 105000,
  deduction: 15000,
  buckets: [
    { rate_pct: 10, in_bucket: 12000, owed: 1200 },
    { rate_pct: 12, in_bucket: 39000, owed: 4680 },
    { rate_pct: 22, in_bucket: 54000, owed: 11880 },
  ],
};

/** The same income against the prior-year slabs (deduction 14,600). */
export const samplePriorSim: SimulateResponse = {
  tax: 18000,
  effective_rate: 15,
  marginal_rate: 22,
  taxable_income: 105400,
  deduction: 14600,
  buckets: [
    { rate_pct: 10, in_bucket: 11675, owed: 1167.5 },
    { rate_pct: 12, in_bucket: 37950, owed: 4554 },
    { rate_pct: 22, in_bucket: 55775, owed: 12278.5 },
  ],
};

export const sampleDiff: DiffResponse = {
  deduction_delta: 400,
  brackets: [
    { rate_pct: 10, threshold_delta: 325 },
    { rate_pct: 12, threshold_delta: 1375 },
    { rate_pct: 22, threshold_delta: 3100 },
  ],
};

export const sampleChat: ChatResponse = {
  answer: "On $120,000 gross your taxable income is $105,000 and the estimated tax is $17,760.",
  citations: [{ doc_year: 2025, page: 4, target_row: "br-22" }],
  tool_calls: [
    {
      name: "calculate_tax",
      args: { income: 120000, filing_status: "single" },
      result: { tax: 17760, marginal_rate: 22 },
    },
  ],
};

export const sampleExtraction: ExtractionAccepted = {
  document_id: "doc-1",
  confidence: "full",
  warnings: [],
  slab_sets: sampleSlabs,
};

// ---------------------------------------------------------------------------
// Fetch mocking
// ---------------------------------------------------------------------------

export interface MockRequest {
  url: URL;
  method: string;
  body: unknown;
}

export type MockRoute = (request: MockRequest) => FetchResponseLike | Promise<FetchResponseLike>;
export type FetchMock = Mock<(input: string, init?: RequestInit) => Promise<FetchResponseLike>>;

/** A Response-shaped reply without depending on the jsdom environment. */
export function jsonResponse(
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

/**
 * A fetch double routed by "METHOD /path" (or bare path). Every call must
 * match a route, so a stray request to any other origin fails loudly.
 */
export function mockFetch(routes: Record<string, MockRoute>): FetchMock {
  const mock = vi.fn(async (input: string, init?: RequestInit): Promise<FetchResponseLike> => {
    const url = new URL(input);
    const method = (init?.method ?? "GET").toUpperCase();
    const handler = routes[`${method} ${url.pathname}`] ?? routes[url.pathname];
    if (!handler) {
      throw new Error(`unmocked request: ${method} ${url.pathname}`);
    }
    return handler({ url, method, body: init?.body ?? null });
  });
  return mock as unknown as FetchMock;
}

export function installFetch(routes: Record<string, MockRoute>): FetchMock {
  const mock = mockFetch(routes);
  vi.stubGlobal("fetch", mock);
  return mock;
}

/** The routes a happy-path workspace needs. */
export function happyRoutes(overrides: Record<string, MockRoute> = {}): Record<string, MockRoute> {
  return {
    "GET /slabs": () => jsonResponse(200, sampleSlabs),
    "POST /simulate": () => jsonResponse(200, sampleSim),
    "POST /chat": () => jsonResponse(200, sampleChat),
    "POST /documents": () => jsonResponse(200, sampleExtraction),
    "GET /diff": () => jsonResponse(200, sampleDiff),
    "POST /session/register": () => jsonResponse(200, { status: "ok", pending_wipe: false }),
    "POST /session/heartbeat": () => jsonResponse(200, { status: "ok", pending_wipe: false }),
    "POST /session/reset": () => jsonResponse(202, { status: "pending", pending_wipe: true }),
    ...overrides,
  };
}

export function renderApp(): RenderResult {
  return render(createElement(WorkspaceShell));
}

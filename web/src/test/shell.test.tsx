import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  happyRoutes,
  installFetch,
  jsonResponse,
  renderApp,
  sampleChat,
  sampleDiff,
  samplePriorSim,
  sampleSim,
  sampleSlabs,
  type MockRoute,
} from "./setup";

const slab2024 = { ...sampleSlabs[0], slab_set_id: "slab-2024-single", tax_year: 2024 };

/** A /slabs route that filters by tax_year like the real store does. */
function slabsRoute(sets: typeof sampleSlabs): MockRoute {
  return (request) => {
    const year = request.url.searchParams.get("tax_year");
    return jsonResponse(
      200,
      year === null ? sets : sets.filter((set) => set.tax_year === Number(year)),
    );
  };
}

/** Drive a real file upload through the dropzone input. */
function uploadPdf(name = "return.pdf"): void {
  fireEvent.change(screen.getByTestId("upload-input"), {
    target: { files: [new File(["%PDF"], name, { type: "application/pdf" })] },
  });
}

function orderedRoutes(
  order: string[],
  overrides: Record<string, MockRoute> = {},
): Record<string, MockRoute> {
  const base = happyRoutes(overrides);
  const wrapped: Record<string, MockRoute> = {};
  for (const [key, handler] of Object.entries(base)) {
    wrapped[key] = (request) => {
      order.push(key);
      return handler(request);
    };
  }
  return wrapped;
}

describe("WorkspaceShell", () => {
  it("starts empty with the copilot disabled", async () => {
    installFetch(happyRoutes({ "GET /slabs": () => jsonResponse(200, []) }));
    renderApp();
    const empty = await screen.findByTestId("slab-empty");
    expect(empty).toHaveTextContent("Upload a PDF to see the extracted brackets.");
    expect(screen.queryByTestId("load-sample")).not.toBeInTheDocument();
    expect(screen.queryByText(/load the sample/i)).not.toBeInTheDocument();
    expect(screen.getByTestId("chat-input")).toBeDisabled();
    expect(screen.getByTestId("context-line")).toHaveTextContent(
      "Uploaded Year - Single filer - Standard deduction applied",
    );
  });

  it("runs /slabs then /simulate in sequence when the year changes", async () => {
    const order: string[] = [];
    const fetchMock = installFetch(
      orderedRoutes(order, { "GET /slabs": slabsRoute([slab2024, sampleSlabs[0]]) }),
    );
    renderApp();
    await screen.findByTestId("slab-row-22");
    await waitFor(() =>
      expect(order.filter((entry) => entry === "POST /simulate").length).toBeGreaterThan(0),
    );
    order.length = 0;

    fireEvent.click(screen.getByRole("button", { name: "Prior Year" }));
    await waitFor(() => expect(order).toContain("POST /simulate"));
    expect(order.lastIndexOf("GET /slabs")).toBeLessThan(order.lastIndexOf("POST /simulate"));

    const slabsCalls = fetchMock.mock.calls.filter(([url]) => String(url).includes("/slabs"));
    expect(String(slabsCalls.at(-1)?.[0])).toContain("tax_year=2024");
  });

  it("sends the current workspace selections with a suggested question", async () => {
    const fetchMock = installFetch(happyRoutes());
    renderApp();
    await screen.findByTestId("slab-row-22");
    await waitFor(() =>
      expect(screen.getByTestId("context-line")).toHaveTextContent(
        "Uploaded Year (2025) - Single filer - Standard deduction applied",
      ),
    );

    fireEvent.click(screen.getByRole("button", { name: "What if I earn $210,000?" }));
    expect(await screen.findByText(sampleChat.answer)).toBeInTheDocument();

    const chatCall = fetchMock.mock.calls.find(([url]) => String(url).endsWith("/chat"));
    const body = JSON.parse(String(chatCall?.[1]?.body)) as Record<string, unknown>;
    expect(body.filing_status).toBe("single");
    expect(body.tax_year).toBe(2025);
    expect(body.income).toBe(120000);
  });

  it("re-runs /slabs for a filing-status change", async () => {
    const fetchMock = installFetch(happyRoutes());
    renderApp();
    await screen.findByTestId("slab-row-22");
    fireEvent.click(screen.getByRole("button", { name: "Married Joint" }));
    await waitFor(() =>
      expect(
        fetchMock.mock.calls.some(([url]) => String(url).includes("filing_status=married_joint")),
      ).toBe(true),
    );
  });

  it("indexes a successful file upload and refreshes the table", async () => {
    const fetchMock = installFetch(happyRoutes());
    renderApp();
    await screen.findByTestId("slab-row-22");
    uploadPdf();
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent(
      "Indexed 1 slab set(s) for tax year 2025 from the document.",
    );
    await waitFor(() => expect(screen.getByTestId("extraction-badge")).toHaveTextContent("1 docs"));
    expect(screen.getByTestId("context-line")).toHaveTextContent(
      "Uploaded Year (2025) - Single filer - Standard deduction applied",
    );
    const documentCall = fetchMock.mock.calls.find(([url]) => String(url).endsWith("/documents"));
    const body = documentCall?.[1]?.body as FormData;
    expect(body.get("file")).toBeInstanceOf(File);
    expect(body.get("sample")).toBeNull();
  });

  it("names every tax year an upload produced", async () => {
    const twoYears = [
      { ...sampleSlabs[0], slab_set_id: "slab-2024-single", tax_year: 2024 },
      sampleSlabs[0],
    ];
    installFetch(
      happyRoutes({
        "POST /documents": () =>
          jsonResponse(200, {
            document_id: "doc-2",
            confidence: "full",
            warnings: [],
            slab_sets: twoYears,
          }),
      }),
    );
    renderApp();
    await screen.findByTestId("slab-row-22");
    uploadPdf();
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent(
      "Indexed 2 slab set(s) for tax years 2024 and 2025 from the document.",
    );
    expect(screen.getByTestId("extraction-badge")).toHaveTextContent("TY 2024, 2025");
  });

  it("shows an upload refusal's envelope message", async () => {
    installFetch(
      happyRoutes({
        "POST /documents": () =>
          jsonResponse(422, {
            code: "EXTRACTION_REFUSED",
            message: "The document has no tax tables.",
          }),
      }),
    );
    renderApp();
    uploadPdf();
    const notice = await screen.findByTestId("upload-notice");
    expect(notice).toHaveTextContent("The document has no tax tables.");
    expect(notice).toHaveAttribute("role", "alert");
  });

  it("adds the Ollama hint to a 503 upload", async () => {
    installFetch(
      happyRoutes({
        "POST /documents": () =>
          jsonResponse(503, {
            code: "MODEL_UNAVAILABLE",
            message: "The model server is unavailable.",
          }),
      }),
    );
    renderApp();
    uploadPdf();
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent("Start Ollama and retry.");
  });

  it("shows the duplicate-year refusal from a 409", async () => {
    installFetch(
      happyRoutes({
        "POST /documents": () =>
          jsonResponse(409, {
            code: "CONFLICT",
            message: "Tax year 2025 is already uploaded; the retained years are unchanged.",
          }),
      }),
    );
    renderApp();
    uploadPdf();
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent(
      "Tax year 2025 is already uploaded",
    );
  });

  it("refuses an oversized file before calling the API", async () => {
    installFetch(happyRoutes());
    renderApp();
    const file = new File(["%PDF"], "huge.pdf", { type: "application/pdf" });
    Object.defineProperty(file, "size", { value: 11 * 1024 * 1024 });
    fireEvent.change(screen.getByTestId("upload-input"), { target: { files: [file] } });
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent("larger than 10 MB");
  });

  it("uploads a chosen PDF through the hidden input", async () => {
    const fetchMock = installFetch(happyRoutes());
    renderApp();
    await screen.findByTestId("slab-row-22");
    const input = screen.getByTestId("upload-input");
    fireEvent.change(input); // no file selected: nothing happens
    expect(screen.queryByTestId("upload-notice")).not.toBeInTheDocument();

    fireEvent.change(input, {
      target: { files: [new File(["%PDF"], "return.pdf", { type: "application/pdf" })] },
    });
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent(
      "Indexed 1 slab set(s) for tax year 2025 from the document.",
    );
    const call = fetchMock.mock.calls.find(([url]) => String(url).endsWith("/documents"));
    const body = call?.[1]?.body as FormData;
    expect(body.get("file")).toBeInstanceOf(File);
  });

  it("Compare YoY fetches /diff and prior-year tax for the delta chips", async () => {
    const fetchMock = installFetch(
      happyRoutes({
        "GET /slabs": slabsRoute([slab2024, sampleSlabs[0]]),
        "POST /simulate": (request) => {
          const body = JSON.parse(String(request.body)) as { tax_year?: number };
          return jsonResponse(200, body.tax_year === 2024 ? samplePriorSim : sampleSim);
        },
        "GET /diff": () => jsonResponse(200, sampleDiff),
      }),
    );
    renderApp();
    await screen.findByTestId("slab-row-22");
    fireEvent.click(screen.getByRole("button", { name: "Compare YoY" }));
    await waitFor(() =>
      expect(screen.getByTestId("slab-total-delta")).toHaveTextContent("-$240 tax"),
    );
    expect(await screen.findByTestId("kpi-tax-delta")).toHaveTextContent("-$240 vs prior year");
    expect(screen.getByTestId("context-line")).toHaveTextContent("Compare YoY (2024 vs 2025)");
    const diffCall = fetchMock.mock.calls.find(([url]) => String(url).includes("/diff"));
    expect(String(diffCall?.[0])).toContain("prior_year=2024");
    expect(String(diffCall?.[0])).toContain("uploaded_year=2025");
    expect(String(diffCall?.[0])).toContain("filing_status=single");
  });

  it("compares a non-consecutive retained pair (2024 vs 2026), never uploaded-minus-one", async () => {
    const slab2026 = { ...sampleSlabs[0], slab_set_id: "slab-2026-single", tax_year: 2026 };
    const serverSlabs: typeof sampleSlabs = [];
    const fetchMock = installFetch(
      happyRoutes({
        "GET /slabs": (request) => {
          const year = request.url.searchParams.get("tax_year");
          return jsonResponse(
            200,
            year === null
              ? serverSlabs
              : serverSlabs.filter((set) => set.tax_year === Number(year)),
          );
        },
        "POST /documents": (request) => {
          const file = (request.body as FormData).get("file") as File;
          const slabSet = file.name.includes("2026") ? slab2026 : slab2024;
          const index = serverSlabs.findIndex((set) => set.tax_year === slabSet.tax_year);
          if (index >= 0) {
            serverSlabs[index] = slabSet;
          } else {
            serverSlabs.push(slabSet);
          }
          return jsonResponse(200, {
            document_id: slabSet.document_id,
            confidence: "full",
            warnings: [],
            slab_sets: [slabSet],
          });
        },
        "POST /simulate": (request) => {
          const body = JSON.parse(String(request.body)) as { tax_year?: number };
          return jsonResponse(200, body.tax_year === 2024 ? samplePriorSim : sampleSim);
        },
        "GET /diff": () => jsonResponse(200, sampleDiff),
      }),
    );
    renderApp();
    expect(await screen.findByTestId("slab-empty")).toBeInTheDocument();

    uploadPdf("return-2024.pdf");
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent(
      "Indexed 1 slab set(s) for tax year 2024 from the document.",
    );
    await waitFor(() => expect(screen.getByTestId("upload-input")).toBeEnabled());

    uploadPdf("return-2026.pdf");
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent(
      "Indexed 1 slab set(s) for tax year 2026 from the document.",
    );
    await waitFor(() =>
      expect(screen.getByTestId("extraction-badge")).toHaveTextContent("TY 2024, 2026"),
    );

    fireEvent.click(screen.getByRole("button", { name: "Compare YoY" }));
    await waitFor(() =>
      expect(screen.getByTestId("slab-total-delta")).toHaveTextContent("-$240 tax"),
    );
    expect(screen.getByTestId("context-line")).toHaveTextContent("Compare YoY (2024 vs 2026)");
    const diffCall = fetchMock.mock.calls.find(([url]) => String(url).includes("/diff"));
    expect(String(diffCall?.[0])).toContain("prior_year=2024");
    expect(String(diffCall?.[0])).toContain("uploaded_year=2026");
    expect(String(diffCall?.[0])).not.toContain("2025");
  });

  it("shows the just-uploaded year in the default view (uploading 2026 then 2024)", async () => {
    const slab2026 = {
      ...sampleSlabs[0],
      slab_set_id: "slab-2026-single",
      tax_year: 2026,
      document_id: "doc-2026",
    };
    const slab2024ForUpload = { ...slab2024, document_id: "doc-2024" };
    const serverSlabs: typeof sampleSlabs = [];
    installFetch(
      happyRoutes({
        "GET /slabs": (request) => {
          const year = request.url.searchParams.get("tax_year");
          return jsonResponse(
            200,
            year === null
              ? serverSlabs
              : serverSlabs.filter((set) => set.tax_year === Number(year)),
          );
        },
        "POST /documents": (request) => {
          const file = (request.body as FormData).get("file") as File;
          const slabSet = file.name.includes("2026") ? slab2026 : slab2024ForUpload;
          if (!serverSlabs.some((set) => set.tax_year === slabSet.tax_year)) {
            serverSlabs.push(slabSet);
          }
          return jsonResponse(200, {
            document_id: slabSet.document_id,
            confidence: "full",
            warnings: [],
            slab_sets: [slabSet],
          });
        },
      }),
    );
    renderApp();
    expect(await screen.findByTestId("slab-empty")).toBeInTheDocument();

    uploadPdf("return-2026.pdf");
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent(
      "Indexed 1 slab set(s) for tax year 2026 from the document.",
    );
    await waitFor(() =>
      expect(screen.getByTestId("context-line")).toHaveTextContent(
        "Uploaded Year (2026) - Single filer - Standard deduction applied",
      ),
    );
    await waitFor(() => expect(screen.getByTestId("upload-input")).toBeEnabled());

    uploadPdf("return-2024.pdf");
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent(
      "Indexed 1 slab set(s) for tax year 2024 from the document.",
    );
    // The second upload is the older year, but the default view follows the
    // just-uploaded year rather than the greater retained year (R-01).
    await waitFor(() =>
      expect(screen.getByTestId("context-line")).toHaveTextContent(
        "Uploaded Year (2024) - Single filer - Standard deduction applied",
      ),
    );
    expect(screen.getByTestId("context-line")).not.toHaveTextContent("(2026)");
    expect(screen.getByTestId("extraction-badge")).toHaveTextContent("TY 2024, 2026");

    // Prior Year is the other retained year (2026), even though the
    // just-uploaded year (2024) is the lesser one.
    fireEvent.click(screen.getByRole("button", { name: "Prior Year" }));
    await waitFor(() =>
      expect(screen.getByTestId("context-line")).toHaveTextContent(
        "Prior Year (2026) - Single filer - Standard deduction applied",
      ),
    );
  });

  it("counts only retained documents in the badge after a third upload evicts the oldest", async () => {
    const slabByYear: Record<number, (typeof sampleSlabs)[number]> = {
      2024: { ...slab2024, document_id: "doc-2024" },
      2025: { ...sampleSlabs[0], document_id: "doc-2025" },
      2026: {
        ...sampleSlabs[0],
        slab_set_id: "slab-2026-single",
        tax_year: 2026,
        document_id: "doc-2026",
      },
    };
    const serverSlabs: typeof sampleSlabs = [];
    installFetch(
      happyRoutes({
        "GET /slabs": (request) => {
          const year = request.url.searchParams.get("tax_year");
          return jsonResponse(
            200,
            year === null
              ? serverSlabs
              : serverSlabs.filter((set) => set.tax_year === Number(year)),
          );
        },
        "POST /documents": (request) => {
          const file = (request.body as FormData).get("file") as File;
          const year = Number(file.name.match(/\d{4}/)?.[0]);
          const slabSet = slabByYear[year];
          serverSlabs.push(slabSet);
          // The server retains the two most recently uploaded years.
          while (serverSlabs.length > 2) {
            serverSlabs.shift();
          }
          return jsonResponse(200, {
            document_id: slabSet.document_id,
            confidence: "full",
            warnings: [],
            slab_sets: [slabSet],
          });
        },
      }),
    );
    renderApp();
    expect(await screen.findByTestId("slab-empty")).toBeInTheDocument();

    uploadPdf("return-2024.pdf");
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent("tax year 2024");
    await waitFor(() => expect(screen.getByTestId("upload-input")).toBeEnabled());

    uploadPdf("return-2025.pdf");
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent("tax year 2025");
    await waitFor(() =>
      expect(screen.getByTestId("extraction-badge")).toHaveTextContent(
        "Extraction verified - 2 docs - TY 2024, 2025",
      ),
    );
    await waitFor(() => expect(screen.getByTestId("upload-input")).toBeEnabled());

    uploadPdf("return-2026.pdf");
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent("tax year 2026");
    // The third upload evicts 2024: the badge counts the two retained
    // documents beside the two retained years, not three uploads (R-02).
    await waitFor(() =>
      expect(screen.getByTestId("extraction-badge")).toHaveTextContent(
        "Extraction verified - 2 docs - TY 2025, 2026",
      ),
    );
    expect(screen.getByTestId("extraction-badge")).not.toHaveTextContent("3 docs");
    expect(screen.getByTestId("extraction-badge")).not.toHaveTextContent("2024");
  });

  it("drops a year evicted by an upload in another tab when this tab regains focus", async () => {
    const slabByYear: Record<number, (typeof sampleSlabs)[number]> = {
      2024: { ...slab2024, document_id: "doc-2024" },
      2025: { ...sampleSlabs[0], document_id: "doc-2025" },
      2026: {
        ...sampleSlabs[0],
        slab_set_id: "slab-2026-single",
        tax_year: 2026,
        document_id: "doc-2026",
      },
    };
    const serverSlabs: typeof sampleSlabs = [];
    // The shared store, as an upload in any tab leaves it: the server
    // retains the two most recently uploaded years.
    const retainUpload = (year: number): void => {
      serverSlabs.push(slabByYear[year]);
      while (serverSlabs.length > 2) {
        serverSlabs.shift();
      }
    };
    installFetch(
      happyRoutes({
        "GET /slabs": (request) => {
          const year = request.url.searchParams.get("tax_year");
          if (year !== null) {
            return jsonResponse(
              200,
              serverSlabs.filter((set) => set.tax_year === Number(year)),
            );
          }
          // Like the real server, an unfiltered listing answers with the
          // latest year's slabs only - it cannot enumerate the pair.
          const latestYear = serverSlabs.reduce(
            (latest, set) => Math.max(latest, set.tax_year),
            Number.NEGATIVE_INFINITY,
          );
          return jsonResponse(
            200,
            serverSlabs.filter((set) => set.tax_year === latestYear),
          );
        },
        "POST /documents": (request) => {
          const file = (request.body as FormData).get("file") as File;
          const year = Number(file.name.match(/\d{4}/)?.[0]);
          retainUpload(year);
          return jsonResponse(200, {
            document_id: slabByYear[year].document_id,
            confidence: "full",
            warnings: [],
            slab_sets: [slabByYear[year]],
          });
        },
      }),
    );
    renderApp();
    expect(await screen.findByTestId("slab-empty")).toBeInTheDocument();

    uploadPdf("return-2024.pdf");
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent("tax year 2024");
    await waitFor(() => expect(screen.getByTestId("upload-input")).toBeEnabled());

    uploadPdf("return-2025.pdf");
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent("tax year 2025");
    await waitFor(() =>
      expect(screen.getByTestId("extraction-badge")).toHaveTextContent(
        "Extraction verified - 2 docs - TY 2024, 2025",
      ),
    );
    expect(screen.getByTestId("slab-total-docs")).toHaveTextContent("2 docs indexed");
    await waitFor(() => expect(screen.getByTestId("upload-input")).toBeEnabled());

    // Another tab uploads 2026: the shared server evicts 2024, but this
    // already-open tab has not heard about it yet.
    retainUpload(2026);
    expect(screen.getByTestId("extraction-badge")).toHaveTextContent("TY 2024, 2025");

    // Regaining focus reconciles this tab with the years the server holds.
    act(() => {
      window.dispatchEvent(new Event("focus"));
    });
    await waitFor(() =>
      expect(screen.getByTestId("extraction-badge")).toHaveTextContent(
        "Extraction verified - 2 docs - TY 2025, 2026",
      ),
    );
    expect(screen.getByTestId("extraction-badge")).not.toHaveTextContent("2024");
    expect(screen.getByTestId("slab-total-docs")).toHaveTextContent("2 docs indexed");
    expect(screen.getByTestId("context-line")).toHaveTextContent(
      "Uploaded Year (2025) - Single filer - Standard deduction applied",
    );

    fireEvent.click(screen.getByRole("button", { name: "Compare YoY" }));
    await waitFor(() =>
      expect(screen.getByTestId("context-line")).toHaveTextContent("Compare YoY (2025 vs 2026)"),
    );
  });

  it("shows compare unavailable when fewer than two years are retained", async () => {
    const fetchMock = installFetch(happyRoutes());
    renderApp();
    await screen.findByTestId("slab-row-22");

    fireEvent.click(screen.getByRole("button", { name: "Compare YoY" }));

    expect(await screen.findByTestId("diff-error")).toHaveTextContent(
      "Upload two tax years to compare them",
    );
    expect(screen.getByTestId("diff-error")).toHaveTextContent("fewer than two years are retained");
    expect(fetchMock.mock.calls.some(([url]) => String(url).includes("/diff"))).toBe(false);
  });

  it("shows the /slabs error and recovers through Retry", async () => {
    let attempts = 0;
    installFetch(
      happyRoutes({
        "GET /slabs": () => {
          attempts += 1;
          return attempts === 1
            ? jsonResponse(500, {
                code: "PERSISTENCE_ERROR",
                message: "The request could not be persisted; no data was changed.",
              })
            : jsonResponse(200, sampleSlabs);
        },
      }),
    );
    renderApp();
    expect(await screen.findByTestId("slab-error")).toHaveTextContent("could not be persisted");
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findByTestId("slab-row-22")).toBeInTheDocument();
  });

  it("keeps the chat usable after an unanswerable exchange", async () => {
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
    renderApp();
    await screen.findByTestId("slab-row-22");
    fireEvent.change(screen.getByTestId("chat-input"), { target: { value: "state tax?" } });
    fireEvent.submit(screen.getByTestId("chat-input").closest("form") as HTMLFormElement);
    expect(await screen.findByText(/not present in the provided records/)).toBeInTheDocument();
    expect(screen.getByTestId("chat-input")).toBeEnabled();
  });
});

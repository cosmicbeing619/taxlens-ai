import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { API_BASE } from "@/lib/api";
import {
  happyRoutes,
  installFetch,
  jsonResponse,
  renderApp,
  sampleChat,
  samplePriorSim,
  sampleSim,
  sampleSlabs,
} from "./setup";

describe("workspace integration", () => {
  it("walks upload -> table -> slider -> chat -> compare against the one API base", async () => {
    const slab2024 = { ...sampleSlabs[0], slab_set_id: "slab-2024-single", tax_year: 2024 };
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
        "POST /simulate": (request) => {
          const body = JSON.parse(String(request.body)) as { tax_year?: number };
          return jsonResponse(200, body.tax_year === 2024 ? samplePriorSim : sampleSim);
        },
      }),
    );
    const user = userEvent.setup();
    renderApp();

    // 1. Upload two PDFs through the file input; the workspace starts empty
    //    and retains exactly the years those uploads produced.
    expect(await screen.findByTestId("slab-empty")).toBeInTheDocument();
    fireEvent.change(screen.getByTestId("upload-input"), {
      target: { files: [new File(["%PDF"], "return-2024.pdf", { type: "application/pdf" })] },
    });
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent("tax year 2024");
    await screen.findByTestId("slab-row-22");
    await waitFor(() => expect(screen.getByTestId("upload-input")).toBeEnabled());

    fireEvent.change(screen.getByTestId("upload-input"), {
      target: { files: [new File(["%PDF"], "return-2026.pdf", { type: "application/pdf" })] },
    });
    expect(await screen.findByTestId("upload-notice")).toHaveTextContent("tax year 2026");
    await screen.findByTestId("slab-row-22");
    await waitFor(() =>
      expect(screen.getByTestId("extraction-badge")).toHaveTextContent("TY 2024, 2026"),
    );

    // 2. Move the slider; the KPI header follows the income.
    fireEvent.change(screen.getByTestId("income-slider"), { target: { value: "210000" } });
    await waitFor(() => expect(screen.getByTestId("income-big")).toHaveTextContent("$210,000"));

    // 3. Ask the copilot; the grounded answer appears in the feed.
    await user.type(screen.getByTestId("chat-input"), "What if I earn $210,000?");
    await user.click(screen.getByTestId("chat-send"));
    expect(await screen.findByText(sampleChat.answer)).toBeInTheDocument();

    // 4. Compare years: /diff supplies the threshold deltas for the retained
    //    pair (2024 vs 2026), never uploaded-year-minus-one.
    await user.click(screen.getByRole("button", { name: "Compare YoY" }));
    await waitFor(() =>
      expect(screen.getByTestId("slab-total-delta")).toHaveTextContent("-$240 tax"),
    );
    const diffCall = fetchMock.mock.calls.find(([url]) => String(url).includes("/diff"));
    expect(String(diffCall?.[0])).toContain("prior_year=2024");
    expect(String(diffCall?.[0])).toContain("uploaded_year=2026");

    // 5. Every request went to the configured API base and nowhere else.
    expect(fetchMock.mock.calls.length).toBeGreaterThan(0);
    for (const [input] of fetchMock.mock.calls) {
      expect(String(input).startsWith(API_BASE)).toBe(true);
    }
  });

  it("ships no analytics, cloud or charting dependency", async () => {
    const pkg = (await import("../../package.json")) as {
      dependencies: Record<string, string>;
      devDependencies: Record<string, string>;
    };
    const names = [...Object.keys(pkg.dependencies), ...Object.keys(pkg.devDependencies)];
    const banned = [
      "@sentry/nextjs",
      "posthog-js",
      "react-ga",
      "mixpanel-browser",
      "chart.js",
      "recharts",
      "d3",
      "apexcharts",
    ];
    for (const dependency of banned) {
      expect(names).not.toContain(dependency);
    }
  });
});

import axe from "axe-core";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { UploadDropzone } from "@/components/upload-dropzone";
import { happyRoutes, installFetch, jsonResponse, renderApp, sampleChat } from "./setup";

/** The pass bar: zero serious or critical violations (color needs real layout). */
async function expectNoSeriousViolations(): Promise<void> {
  const results = await axe.run(document.body, {
    rules: { "color-contrast": { enabled: false } },
  });
  const serious = results.violations.filter(
    (violation) => violation.impact === "serious" || violation.impact === "critical",
  );
  expect(serious.map((violation) => `${violation.id}: ${violation.help}`)).toEqual([]);
}

describe("accessibility", () => {
  it("has no serious violations in the empty workspace", async () => {
    installFetch(happyRoutes({ "GET /slabs": () => jsonResponse(200, []) }));
    renderApp();
    await screen.findByTestId("slab-empty");
    await expectNoSeriousViolations();
  });

  it("has no serious violations with slabs, KPIs and the simulator", async () => {
    installFetch(happyRoutes());
    renderApp();
    await screen.findByTestId("slab-row-22");
    await waitFor(() => expect(screen.getByTestId("kpi-tax")).toHaveTextContent("$17,760"));
    await expectNoSeriousViolations();
  });

  it("has no serious violations in the slab error state", async () => {
    installFetch(
      happyRoutes({
        "GET /slabs": () =>
          jsonResponse(500, { code: "PERSISTENCE_ERROR", message: "Could not read the store." }),
      }),
    );
    renderApp();
    await screen.findByTestId("slab-error");
    await expectNoSeriousViolations();
  });

  it("has no serious violations after a copilot exchange", async () => {
    installFetch(happyRoutes());
    const user = userEvent.setup();
    renderApp();
    await screen.findByTestId("slab-row-22");
    await user.type(screen.getByTestId("chat-input"), "What is my tax?");
    await user.click(screen.getByTestId("chat-send"));
    await screen.findByText(sampleChat.answer);
    await expectNoSeriousViolations();
  });

  it("has no serious violations at zero income", async () => {
    installFetch(happyRoutes());
    renderApp();
    await screen.findByTestId("slab-row-22");
    fireEvent.change(screen.getByTestId("income-slider"), { target: { value: "0" } });
    await screen.findByTestId("bar-zero");
    await expectNoSeriousViolations();
  });

  it("is operable by keyboard alone: slider, preset, composer and citation", async () => {
    installFetch(happyRoutes());
    const user = userEvent.setup();
    renderApp();
    await screen.findByTestId("slab-row-22");

    const reached = new Set<string>();
    for (let step = 0; step < 30; step += 1) {
      await user.tab();
      const active = document.activeElement;
      if (!(active instanceof HTMLElement)) {
        continue;
      }
      reached.add(
        active.dataset.testid ??
          active.getAttribute("aria-label") ??
          active.textContent?.trim() ??
          active.tagName,
      );
    }
    expect(reached).toContain("income-slider");
    expect(reached).toContain("chat-input");
    expect(reached).toContain("upload-button");
    expect([...reached].some((label) => label.startsWith("preset-"))).toBe(true);

    const input = screen.getByTestId("chat-input");
    input.focus();
    await user.keyboard("what is my tax?{Enter}");
    await screen.findByText(sampleChat.answer);

    const pill = await screen.findByTestId("citation-pill");
    pill.focus();
    await user.keyboard("{Enter}");
    await waitFor(() => expect(screen.getByTestId("slab-row-22")).toHaveFocus());
  });

  it("upload control is a keyboard-operable button, disabled while uploading (FR3.1)", async () => {
    const onUpload = vi.fn();
    const onReject = vi.fn();
    const { rerender } = render(
      <UploadDropzone onUpload={onUpload} onReject={onReject} disabled={false} />,
    );
    const user = userEvent.setup();
    const button = screen.getByTestId("upload-button");
    const input = screen.getByTestId("upload-input");

    expect(button.tagName).toBe("BUTTON");
    expect(button).toBeEnabled();
    expect(input).toBeEnabled();
    await expectNoSeriousViolations();

    // Keyboard activation (Enter and Space) reaches the hidden file input.
    let pickerClicks = 0;
    input.addEventListener("click", () => {
      pickerClicks += 1;
    });
    button.focus();
    await user.keyboard("{Enter}");
    expect(pickerClicks).toBe(1);
    await user.keyboard(" ");
    expect(pickerClicks).toBe(2);

    // The chosen file still flows through the input's change handler.
    fireEvent.change(input, {
      target: { files: [new File(["%PDF"], "return.pdf", { type: "application/pdf" })] },
    });
    expect(onUpload).toHaveBeenCalledTimes(1);
    expect(onUpload.mock.calls[0]?.[0]).toBeInstanceOf(File);

    rerender(<UploadDropzone onUpload={onUpload} onReject={onReject} disabled={true} />);
    expect(screen.getByTestId("upload-button")).toBeDisabled();
    expect(screen.getByTestId("upload-input")).toBeDisabled();
  });
});

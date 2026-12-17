import { act, renderHook } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  TAB_HEARTBEAT_MS,
  TAB_ID_STORAGE_KEY,
  TAB_REGISTRY_STORAGE_KEY,
  TAB_STALE_MS,
  useTabSession,
  type TabSessionClient,
} from "@/hooks/use-tab-session";

function fakeClient(): TabSessionClient & {
  registerSession: ReturnType<typeof vi.fn>;
  heartbeatSession: ReturnType<typeof vi.fn>;
  endSession: ReturnType<typeof vi.fn>;
} {
  return {
    registerSession: vi.fn(async () => ({ status: "ok", pending_wipe: false })),
    heartbeatSession: vi.fn(async () => ({ status: "ok", pending_wipe: false })),
    endSession: vi.fn(() => true),
  };
}

function registry(): Record<string, number> {
  const raw = window.localStorage.getItem(TAB_REGISTRY_STORAGE_KEY);
  return raw ? (JSON.parse(raw) as Record<string, number>) : {};
}

function seedTab(tabId: string): void {
  window.sessionStorage.setItem(TAB_ID_STORAGE_KEY, tabId);
}

describe("useTabSession", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    window.localStorage.clear();
    window.sessionStorage.clear();
  });

  it("creates a tab id in sessionStorage, registers it, and records it in the shared registry", () => {
    const client = fakeClient();
    const { result } = renderHook(() => useTabSession(client));

    expect(result.current).toBeTruthy();
    expect(window.sessionStorage.getItem(TAB_ID_STORAGE_KEY)).toBe(result.current);
    expect(client.registerSession).toHaveBeenCalledTimes(1);
    expect(client.registerSession).toHaveBeenCalledWith(result.current);
    expect(registry()).toEqual({ [result.current]: Date.now() });
  });

  it("reuses the tab id already in sessionStorage", () => {
    seedTab("tab-self");
    const client = fakeClient();
    const { result } = renderHook(() => useTabSession(client));

    expect(result.current).toBe("tab-self");
    expect(client.registerSession).toHaveBeenCalledWith("tab-self");
  });

  it("heartbeats every 5 s and refreshes the registry last-seen", () => {
    seedTab("tab-self");
    const client = fakeClient();
    renderHook(() => useTabSession(client));
    const registeredAt = Date.now();

    act(() => {
      vi.advanceTimersByTime(TAB_HEARTBEAT_MS);
    });
    expect(client.heartbeatSession).toHaveBeenCalledTimes(1);
    expect(client.heartbeatSession).toHaveBeenCalledWith("tab-self");
    expect(registry()["tab-self"]).toBe(registeredAt + TAB_HEARTBEAT_MS);

    act(() => {
      vi.advanceTimersByTime(TAB_HEARTBEAT_MS);
    });
    expect(client.heartbeatSession).toHaveBeenCalledTimes(2);
    expect(registry()["tab-self"]).toBe(registeredAt + 2 * TAB_HEARTBEAT_MS);
  });

  it("prunes stale registry entries on load while keeping live ones", () => {
    const now = Date.now();
    window.localStorage.setItem(
      TAB_REGISTRY_STORAGE_KEY,
      JSON.stringify({
        "tab-stale": now - TAB_STALE_MS - 1_000,
        "tab-live": now - 1_000,
      }),
    );
    seedTab("tab-self");
    const client = fakeClient();
    renderHook(() => useTabSession(client));

    expect(registry()).toEqual({ "tab-live": now - 1_000, "tab-self": now });
  });

  it("prunes a tab that stops heartbeating while this tab stays registered", () => {
    const now = Date.now();
    window.localStorage.setItem(TAB_REGISTRY_STORAGE_KEY, JSON.stringify({ "tab-other": now }));
    seedTab("tab-self");
    const client = fakeClient();
    renderHook(() => useTabSession(client));

    act(() => {
      vi.advanceTimersByTime(TAB_STALE_MS + TAB_HEARTBEAT_MS);
    });

    expect(registry()["tab-other"]).toBeUndefined();
    expect(registry()["tab-self"]).toBe(now + TAB_STALE_MS + TAB_HEARTBEAT_MS);
    expect(client.endSession).not.toHaveBeenCalled();
  });

  it("does not beacon the end-session reset while another tab remains", () => {
    const now = Date.now();
    window.localStorage.setItem(TAB_REGISTRY_STORAGE_KEY, JSON.stringify({ "tab-other": now }));
    seedTab("tab-self");
    const client = fakeClient();
    renderHook(() => useTabSession(client));

    act(() => {
      window.dispatchEvent(new Event("pagehide"));
    });

    expect(client.endSession).not.toHaveBeenCalled();
    expect(registry()).toEqual({ "tab-other": now });
  });

  it("beacons the end-session reset when the last tab hides", () => {
    seedTab("tab-self");
    const client = fakeClient();
    renderHook(() => useTabSession(client));

    act(() => {
      window.dispatchEvent(new Event("pagehide"));
    });

    expect(client.endSession).toHaveBeenCalledTimes(1);
    expect(registry()).toEqual({});
  });

  it("re-registration after a pagehide keeps the session (refresh within the tab)", () => {
    seedTab("tab-self");
    const client = fakeClient();
    const first = renderHook(() => useTabSession(client));

    act(() => {
      window.dispatchEvent(new Event("pagehide"));
    });
    expect(client.endSession).toHaveBeenCalledTimes(1);

    // The same tab reloads: sessionStorage kept its id, so it re-registers,
    // which cancels the pending server wipe and keeps the uploaded years.
    first.unmount();
    renderHook(() => useTabSession(client));

    expect(client.registerSession).toHaveBeenCalledTimes(2);
    expect(client.registerSession).toHaveBeenLastCalledWith("tab-self");
    expect(registry()).toEqual({ "tab-self": Date.now() });
  });

  it("does not beacon on pagehide when localStorage is blocked/unavailable", () => {
    seedTab("tab-self");
    const client = fakeClient();
    const blockedStorage = {
      getItem: () => {
        throw new Error("localStorage is blocked");
      },
      setItem: () => {
        throw new Error("localStorage is blocked");
      },
      removeItem: () => {
        throw new Error("localStorage is blocked");
      },
      clear: () => undefined,
      key: () => null,
      length: 0,
    } as unknown as Storage;
    const availableStorage = window.localStorage;
    Object.defineProperty(window, "localStorage", { configurable: true, value: blockedStorage });
    try {
      renderHook(() => useTabSession(client));

      // Server-side registration and heartbeat still run for a live tab...
      expect(client.registerSession).toHaveBeenCalledWith("tab-self");
      act(() => {
        vi.advanceTimersByTime(TAB_HEARTBEAT_MS);
      });
      expect(client.heartbeatSession).toHaveBeenCalledWith("tab-self");

      // ...but a tab that cannot read the registry cannot know it is the
      // last tab, so pagehide must not send the end-session beacon (R-03).
      act(() => {
        window.dispatchEvent(new Event("pagehide"));
      });
      expect(client.endSession).not.toHaveBeenCalled();
    } finally {
      Object.defineProperty(window, "localStorage", {
        configurable: true,
        value: availableStorage,
      });
    }
  });
});

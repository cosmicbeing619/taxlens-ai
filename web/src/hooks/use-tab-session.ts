"use client";

import { useEffect, useState } from "react";
import { apiClient, type ApiClient } from "@/lib/api";

/** sessionStorage key holding this tab's id (survives a refresh in the tab). */
export const TAB_ID_STORAGE_KEY = "taxlens-tab-id";

/** localStorage key holding the shared registry: `{ tab_id: last_seen_ms }`. */
export const TAB_REGISTRY_STORAGE_KEY = "taxlens-tabs";

/** How often an open tab refreshes its registry entry and heartbeats. */
export const TAB_HEARTBEAT_MS = 5_000;

/** Entries unseen for longer than this are stale and pruned (ADR-002). */
export const TAB_STALE_MS = 30_000;

/** The session transport the hook needs; the full client by default. */
export type TabSessionClient = Pick<
  ApiClient,
  "registerSession" | "heartbeatSession" | "endSession"
>;

type TabRegistry = Record<string, number>;

function generateTabId(): string {
  const cryptoObject = globalThis.crypto as Crypto | undefined;
  if (cryptoObject && typeof cryptoObject.randomUUID === "function") {
    return cryptoObject.randomUUID();
  }
  return `tab-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

function getOrCreateTabId(): string {
  try {
    const existing = window.sessionStorage.getItem(TAB_ID_STORAGE_KEY);
    if (existing) {
      return existing;
    }
  } catch {
    // Storage unavailable (for example a blocked profile): keep an ephemeral id.
  }
  const tabId = generateTabId();
  try {
    window.sessionStorage.setItem(TAB_ID_STORAGE_KEY, tabId);
  } catch {
    // The ephemeral id still identifies this tab for its lifetime.
  }
  return tabId;
}

/**
 * Read the shared registry, or `null` when it cannot be read: localStorage
 * is unavailable/blocked (a throwing `getItem`), or its value is malformed.
 * `null` is deliberately distinct from a genuinely empty registry - a tab
 * that cannot read the registry cannot know whether it is the last tab, so
 * it must not act as if it were (R-03).
 */
function readRegistry(): TabRegistry | null {
  try {
    const raw = window.localStorage.getItem(TAB_REGISTRY_STORAGE_KEY);
    if (!raw) {
      return {};
    }
    const parsed = JSON.parse(raw) as unknown;
    if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) {
      return null;
    }
    const registry: TabRegistry = {};
    for (const [tabId, lastSeen] of Object.entries(parsed)) {
      if (typeof lastSeen === "number" && Number.isFinite(lastSeen)) {
        registry[tabId] = lastSeen;
      }
    }
    return registry;
  } catch {
    return null;
  }
}

/** Persist the registry; `false` when localStorage cannot be written. */
function writeRegistry(registry: TabRegistry): boolean {
  try {
    window.localStorage.setItem(TAB_REGISTRY_STORAGE_KEY, JSON.stringify(registry));
    return true;
  } catch {
    return false;
  }
}

/** Drop entries unseen for more than the stale window. */
function pruneStale(registry: TabRegistry, now: number): TabRegistry {
  return Object.fromEntries(
    Object.entries(registry).filter(([, lastSeen]) => now - lastSeen <= TAB_STALE_MS),
  );
}

function upsertTab(tabId: string, now: number): void {
  const read = readRegistry();
  if (read === null) {
    // Blocked registry: this tab cannot join the shared registry and simply
    // re-reads as unavailable later. Server registration/heartbeat still
    // run, so a live tab still cancels any pending server wipe.
    return;
  }
  const registry = pruneStale(read, now);
  registry[tabId] = now;
  writeRegistry(registry);
}

/**
 * Track this tab in the shared browser registry and keep the server session
 * alive (FR5.2 client side, ADR-002).
 *
 * The tab id lives in sessionStorage, so a refresh re-registers the same tab
 * and the server cancels any pending wipe. The registry lives in localStorage
 * with a last-seen timestamp per tab, refreshed by a 5 s heartbeat; entries
 * unseen for 30 s are pruned on every load/unload update. On pagehide the tab
 * removes its own entry and, only when the registry is then empty, sends the
 * end-session beacon. A duplicated tab id is harmless: any live registration
 * or heartbeat cancels the server-side pending wipe.
 *
 * Blocked storage (R-03): when localStorage cannot be read, the registry is
 * unavailable rather than empty, so the tab cannot know it is the last tab.
 * Such a tab still registers and heartbeats server-side, but on pagehide it
 * does not send the end-session beacon - the backend-start wipe remains the
 * backstop, exactly as for a tab that crashes without a pagehide.
 */
export function useTabSession(client: TabSessionClient = apiClient): string {
  const [tabId] = useState<string>(getOrCreateTabId);

  useEffect(() => {
    upsertTab(tabId, Date.now());
    void client.registerSession(tabId).catch(() => undefined);

    const heartbeat = window.setInterval(() => {
      upsertTab(tabId, Date.now());
      void client.heartbeatSession(tabId).catch(() => undefined);
    }, TAB_HEARTBEAT_MS);

    const handlePagehide = (): void => {
      const read = readRegistry();
      if (read === null) {
        // The registry cannot be read, so this tab cannot tell whether
        // another tab is still open (R-03): never beacon as the last tab.
        return;
      }
      const registry = pruneStale(read, Date.now());
      delete registry[tabId];
      if (!writeRegistry(registry)) {
        // The removal could not be persisted; do not beacon on the strength
        // of a registry other tabs have not seen updated.
        return;
      }
      if (Object.keys(registry).length === 0) {
        client.endSession();
      }
    };
    window.addEventListener("pagehide", handlePagehide);

    return () => {
      window.clearInterval(heartbeat);
      window.removeEventListener("pagehide", handlePagehide);
    };
  }, [client, tabId]);

  return tabId;
}

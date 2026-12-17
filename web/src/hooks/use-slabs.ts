"use client";

import { useCallback, useEffect, useState } from "react";
import { apiClient, describeError, isCancelled, type FilingStatus, type SlabSet } from "@/lib/api";

export interface SlabsQuery {
  taxYear?: number;
  filingStatus: FilingStatus;
  enabled?: boolean;
  /** Bumped after an upload so the same year re-fetches. */
  refreshKey?: number;
}

export interface SlabsResult {
  slabs: SlabSet[];
  loading: boolean;
  error: string | null;
  reload: () => void;
}

/** GET /slabs for one year/status; a selection change cancels queued requests. */
export function useSlabs({
  taxYear,
  filingStatus,
  enabled = true,
  refreshKey = 0,
}: SlabsQuery): SlabsResult {
  const [slabs, setSlabs] = useState<SlabSet[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [localKey, setLocalKey] = useState(0);

  useEffect(() => {
    if (!enabled) {
      return;
    }
    let active = true;
    // The new selection wins over anything still queued for the old one.
    apiClient.cancelSelectionRequests();
    setLoading(true);
    setError(null);
    apiClient
      .fetchSlabs({ taxYear, filingStatus })
      .then((result) => {
        if (active) {
          setSlabs(result);
        }
      })
      .catch((reason: unknown) => {
        if (!active || isCancelled(reason)) {
          return;
        }
        setSlabs([]);
        setError(describeError(reason));
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [taxYear, filingStatus, enabled, refreshKey, localKey]);

  const reload = useCallback(() => setLocalKey((value) => value + 1), []);

  return { slabs, loading, error, reload };
}

"use client";

import { useEffect, useState } from "react";
import {
  apiClient,
  describeError,
  isCancelled,
  type FilingStatus,
  type SimulateResponse,
} from "@/lib/api";

export interface SimulateOptions {
  income: number;
  filingStatus: FilingStatus;
  taxYear?: number;
  enabled?: boolean;
  /** Slider debounce; one request per settled value (NFR1.2). */
  debounceMs?: number;
}

export interface SimulateResult {
  result: SimulateResponse | null;
  loading: boolean;
  error: string | null;
}

/** POST /simulate, debounced, serialized by the shared queue. */
export function useSimulate({
  income,
  filingStatus,
  taxYear,
  enabled = true,
  debounceMs = 150,
}: SimulateOptions): SimulateResult {
  const [result, setResult] = useState<SimulateResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!enabled) {
      setResult(null);
      setError(null);
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    setError(null);
    const handle = setTimeout(() => {
      apiClient
        .simulate({
          income,
          filing_status: filingStatus,
          ...(taxYear !== undefined ? { tax_year: taxYear } : {}),
        })
        .then((value) => {
          if (active) {
            setResult(value);
          }
        })
        .catch((reason: unknown) => {
          if (active && !isCancelled(reason)) {
            setError(describeError(reason));
          }
        })
        .finally(() => {
          if (active) {
            setLoading(false);
          }
        });
    }, debounceMs);
    return () => {
      active = false;
      clearTimeout(handle);
    };
  }, [income, filingStatus, taxYear, enabled, debounceMs]);

  return { result, loading, error };
}

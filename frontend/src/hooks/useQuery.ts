"use client";

import { useState } from "react";
import { fetchQuery } from "@/lib/api-client";
import type { ChartType, QueryResponse } from "@/types";

export function useQuery() {
  const [data, setData] = useState<QueryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(question: string, chartType: ChartType) {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchQuery(question, chartType);
      setData(result);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  return { data, loading, error, run };
}

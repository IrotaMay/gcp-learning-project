"use client";

import { useEffect } from "react";
import { AISummary } from "@/components/AISummary";
import { ChartView } from "@/components/ChartView";
import { QueryPanel } from "@/components/QueryPanel";
import { SqlPreview } from "@/components/SqlPreview";
import { useAnalyze } from "@/hooks/useAnalyze";
import { useQuery } from "@/hooks/useQuery";
import type { ChartType } from "@/types";

export default function Page() {
  const { data, loading, error: queryError, run } = useQuery();
  const { text, streaming, error: analyzeError, start: startAnalyze } = useAnalyze();

  // BigQuery の結果が返ったら Gemini 分析を自動開始
  useEffect(() => {
    if (!data) return;
    startAnalyze({
      question: "",         // QueryPanel から受け取るには state lift が必要。MVP ではシンプルに固定
      sql: data.sql,
      rows: data.rows,
    });
  }, [data]); // eslint-disable-line react-hooks/exhaustive-deps

  function handleSubmit(question: string, chartType: ChartType) {
    run(question, chartType);
  }

  return (
    <main className="min-h-screen bg-gray-50 p-6">
      <div className="mx-auto max-w-5xl space-y-6">
        <h1 className="text-2xl font-bold text-gray-900">
          GitHub Analytics — BigQuery × Vertex AI
        </h1>

        <QueryPanel onSubmit={handleSubmit} loading={loading} />

        {queryError && (
          <div className="rounded-lg bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-600">
            {queryError}
          </div>
        )}

        {data && (
          <>
            <div className="bg-white rounded-xl border border-gray-200 p-5 shadow-sm">
              <h2 className="text-lg font-semibold mb-4 text-gray-800">グラフ</h2>
              <ChartView config={data.chart_config} chartType="bar" />
            </div>

            <SqlPreview
              sql={data.sql}
              bytesProcessed={data.bytes_processed}
              executionMs={data.execution_ms}
            />

            <AISummary text={text} streaming={streaming} error={analyzeError} />
          </>
        )}
      </div>
    </main>
  );
}

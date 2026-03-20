"use client";

import { useState } from "react";
import type { ChartType } from "@/types";

const EXAMPLES = [
  "コミット数が多いリポジトリ TOP10",
  "言語の分布",
  "月別コミット数の推移",
  "年別コミット数の推移",
  "ライセンスの分布",
  "アクティブな作者ランキング",
];

interface Props {
  onSubmit: (question: string, chartType: ChartType) => void;
  loading: boolean;
}

export function QueryPanel({ onSubmit, loading }: Props) {
  const [question, setQuestion] = useState("");
  const [chartType, setChartType] = useState<ChartType>("bar");

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!question.trim()) return;
    onSubmit(question.trim(), chartType);
  }

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5 shadow-sm">
      <h2 className="text-lg font-semibold mb-3 text-gray-800">クエリ</h2>

      <form onSubmit={handleSubmit} className="space-y-3">
        <textarea
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
          rows={2}
          placeholder="例: コミット数が多いリポジトリ TOP10"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />

        <div className="flex items-center gap-3">
          <label className="text-sm text-gray-600">グラフ種類:</label>
          {(["bar", "line", "pie", "table"] as ChartType[]).map((t) => (
            <label key={t} className="flex items-center gap-1 text-sm cursor-pointer">
              <input
                type="radio"
                name="chartType"
                value={t}
                checked={chartType === t}
                onChange={() => setChartType(t)}
              />
              {t}
            </label>
          ))}
        </div>

        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="w-full rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50 transition"
        >
          {loading ? "実行中..." : "実行"}
        </button>
      </form>

      <div className="mt-4">
        <p className="text-xs text-gray-500 mb-2">サンプルクエリ:</p>
        <div className="flex flex-wrap gap-2">
          {EXAMPLES.map((ex) => (
            <button
              key={ex}
              onClick={() => setQuestion(ex)}
              className="rounded-full border border-gray-300 px-3 py-1 text-xs text-gray-600 hover:bg-gray-50 transition"
            >
              {ex}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

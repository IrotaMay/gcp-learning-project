"use client";

import { useState } from "react";

interface Props {
  sql: string;
  bytesProcessed: number;
  executionMs: number;
}

export function SqlPreview({ sql, bytesProcessed, executionMs }: Props) {
  const [open, setOpen] = useState(false);
  const gb = (bytesProcessed / 1024 ** 3).toFixed(2);

  return (
    <div className="rounded-lg border border-gray-200 bg-gray-50 text-sm">
      <button
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between px-4 py-2 text-gray-600 hover:bg-gray-100 transition rounded-lg"
      >
        <span className="font-mono text-xs">SQL を表示</span>
        <span className="text-xs text-gray-400">
          {gb} GB スキャン / {executionMs} ms
        </span>
      </button>

      {open && (
        <pre className="overflow-auto px-4 pb-4 text-xs text-gray-700 font-mono leading-relaxed">
          {sql}
        </pre>
      )}
    </div>
  );
}

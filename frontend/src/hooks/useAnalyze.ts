"use client";

import { useCallback, useRef, useState } from "react";
import { openAnalyzeStream } from "@/lib/api-client";
import type { AnalyzeRequest } from "@/types";

export function useAnalyze() {
  const [text, setText] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const start = useCallback((req: AnalyzeRequest) => {
    // 前回のストリームをキャンセル
    abortRef.current?.abort();
    const ac = new AbortController();
    abortRef.current = ac;

    setText("");
    setStreaming(true);
    setError(null);

    openAnalyzeStream(
      req,
      (token) => setText((prev) => prev + token),
      () => setStreaming(false),
      (msg) => { setError(msg); setStreaming(false); },
      ac.signal
    );
  }, []);

  const stop = useCallback(() => {
    abortRef.current?.abort();
    setStreaming(false);
  }, []);

  return { text, streaming, error, start, stop };
}

"use client";

interface Props {
  text: string;
  streaming: boolean;
  error: string | null;
}

export function AISummary({ text, streaming, error }: Props) {
  if (!text && !streaming && !error) return null;

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5 shadow-sm">
      <div className="flex items-center gap-2 mb-3">
        <span className="text-lg font-semibold text-gray-800">AI 分析</span>
        {streaming && (
          <span className="inline-flex gap-1">
            {[0, 1, 2].map((i) => (
              <span
                key={i}
                className="block w-1.5 h-1.5 rounded-full bg-blue-500 animate-bounce"
                style={{ animationDelay: `${i * 0.15}s` }}
              />
            ))}
          </span>
        )}
      </div>

      {error ? (
        <p className="text-sm text-red-500">{error}</p>
      ) : (
        <div className="prose prose-sm max-w-none text-gray-700 whitespace-pre-wrap">
          {text}
          {streaming && <span className="animate-pulse">▌</span>}
        </div>
      )}
    </div>
  );
}

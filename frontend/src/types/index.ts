export type ChartType = "bar" | "line" | "pie" | "table";

export interface ColumnMeta {
  name: string;
  type: "string" | "number" | "date";
}

export interface ChartConfig {
  x_key: string;
  y_keys: string[];
  data: Record<string, unknown>[];
}

export interface QueryResponse {
  sql: string;
  rows: Record<string, unknown>[];
  columns: ColumnMeta[];
  chart_config: ChartConfig;
  bytes_processed: number;
  execution_ms: number;
}

export interface AnalyzeRequest {
  question: string;
  sql: string;
  rows: Record<string, unknown>[];
  context?: string;
}

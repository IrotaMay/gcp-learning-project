import time
from datetime import date

from google.cloud import bigquery

from app.config import settings
from app.models.response import ChartConfig, ColumnMeta, QueryResponse, SchemaField, SchemaResponse, TableSchema
from app.utils.cost_guard import dry_run


# --- BigQuery タイプ → フロントエンド用タイプ変換 ---
_BQ_TYPE_MAP = {
    "STRING": "string",
    "BYTES": "string",
    "INTEGER": "number",
    "INT64": "number",
    "FLOAT": "number",
    "FLOAT64": "number",
    "NUMERIC": "number",
    "BIGNUMERIC": "number",
    "BOOLEAN": "string",
    "BOOL": "string",
    "TIMESTAMP": "date",
    "DATE": "date",
    "DATETIME": "date",
    "TIME": "date",
    "RECORD": "string",
    "STRUCT": "string",
}

# github_repos の主要テーブル説明
_TABLE_DESCRIPTIONS = {
    "commits": "Git コミット履歴（~21億行）。author, message, diff 情報を含む",
    "files": "リポジトリ内ファイル一覧（~22億行）",
    "contents": "ファイル本文（~1.5億行）★スキャン注意",
    "languages": "リポジトリの言語内訳（~5千万行）",
    "licenses": "リポジトリのライセンス情報（~3千万行）",
}


def _serialize_value(v):
    if isinstance(v, (date,)):
        return v.isoformat()
    if isinstance(v, bytes):
        return v.hex()
    return v


def _rows_to_dicts(rows: list[bigquery.Row]) -> list[dict]:
    return [
        {k: _serialize_value(v) for k, v in dict(row).items()}
        for row in rows
    ]


def _infer_column_type(field: bigquery.SchemaField) -> str:
    return _BQ_TYPE_MAP.get(field.field_type, "string")


def _build_chart_config(rows: list[dict], columns: list[ColumnMeta]) -> ChartConfig:
    """
    カラム型から x / y キーを自動推定し Recharts 用 config を生成する。
    """
    string_cols = [c.name for c in columns if c.type == "string"]
    number_cols = [c.name for c in columns if c.type == "number"]
    date_cols = [c.name for c in columns if c.type == "date"]

    x_key = date_cols[0] if date_cols else (string_cols[0] if string_cols else columns[0].name)
    y_keys = number_cols if number_cols else [c.name for c in columns if c.name != x_key][:3]

    return ChartConfig(x_key=x_key, y_keys=y_keys, data=rows)


class BigQueryService:
    def __init__(self):
        self._client = bigquery.Client(project=settings.gcp_project_id)

    def run_query(self, sql: str, limit: int = 100) -> QueryResponse:
        # LIMIT が SQL に含まれていない場合は付与
        safe_sql = sql if "LIMIT" in sql.upper() else f"{sql}\nLIMIT {limit}"

        # コスト確認 (dry-run)
        estimated_bytes = dry_run(self._client, safe_sql)

        # 実行
        start = time.monotonic()
        job = self._client.query(safe_sql)
        result = job.result()
        elapsed_ms = int((time.monotonic() - start) * 1000)

        schema = result.schema
        raw_rows = list(result)

        columns = [
            ColumnMeta(name=f.name, type=_infer_column_type(f))
            for f in schema
        ]
        rows = _rows_to_dicts(raw_rows)
        chart_config = _build_chart_config(rows, columns)

        return QueryResponse(
            sql=safe_sql,
            rows=rows,
            columns=columns,
            chart_config=chart_config,
            bytes_processed=estimated_bytes,
            execution_ms=elapsed_ms,
        )

    def get_schema(self) -> SchemaResponse:
        dataset_ref = "bigquery-public-data.github_repos"
        tables_meta: list[TableSchema] = []

        for table_id, description in _TABLE_DESCRIPTIONS.items():
            try:
                table = self._client.get_table(f"{dataset_ref}.{table_id}")
                fields = _parse_schema_fields(table.schema)
            except Exception:
                fields = []

            tables_meta.append(TableSchema(
                table_id=table_id,
                description=description,
                fields=fields,
            ))

        return SchemaResponse(tables=tables_meta)


def _parse_schema_fields(schema: list[bigquery.SchemaField]) -> list[SchemaField]:
    result = []
    for f in schema:
        nested = _parse_schema_fields(f.fields) if f.fields else []
        result.append(SchemaField(
            name=f.name,
            type=f.field_type,
            description=f.description or "",
            fields=nested,
        ))
    return result

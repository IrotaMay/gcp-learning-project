from pydantic import BaseModel


class ColumnMeta(BaseModel):
    name: str
    type: str  # "string" | "number" | "date"


class ChartConfig(BaseModel):
    x_key: str
    y_keys: list[str]
    data: list[dict]


class QueryResponse(BaseModel):
    sql: str
    rows: list[dict]
    columns: list[ColumnMeta]
    chart_config: ChartConfig
    bytes_processed: int
    execution_ms: int


class SchemaField(BaseModel):
    name: str
    type: str
    description: str = ""
    fields: list["SchemaField"] = []


class TableSchema(BaseModel):
    table_id: str
    description: str
    fields: list[SchemaField]


class SchemaResponse(BaseModel):
    tables: list[TableSchema]

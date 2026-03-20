from typing import Literal
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    chart_type: Literal["bar", "line", "pie", "table"] = "bar"
    limit: int = Field(default=100, ge=1, le=1000)


class AnalyzeRequest(BaseModel):
    question: str
    sql: str
    rows: list[dict]
    context: str = ""

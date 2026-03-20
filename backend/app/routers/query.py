from fastapi import APIRouter, HTTPException

from app.models.request import QueryRequest
from app.models.response import QueryResponse
from app.services.bigquery import BigQueryService
from app.services.nl_to_sql import match_template

router = APIRouter(prefix="/api")
_bq = BigQueryService()


@router.post("/query", response_model=QueryResponse)
def run_query(req: QueryRequest) -> QueryResponse:
    sql = match_template(req.question, limit=req.limit)
    if sql is None:
        raise HTTPException(
            status_code=422,
            detail=(
                "質問に対応するクエリテンプレートが見つかりませんでした。"
                " 例: 'コミット数が多いリポジトリTOP10'、'言語分布'、'月別コミット数'"
            ),
        )
    return _bq.run_query(sql, limit=req.limit)

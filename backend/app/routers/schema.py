from fastapi import APIRouter

from app.models.response import SchemaResponse
from app.services.bigquery import BigQueryService

router = APIRouter(prefix="/api")
_bq = BigQueryService()


@router.get("/schema", response_model=SchemaResponse)
def get_schema() -> SchemaResponse:
    return _bq.get_schema()

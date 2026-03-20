from google.cloud import bigquery
from fastapi import HTTPException

from app.config import settings


def dry_run(client: bigquery.Client, sql: str) -> int:
    """
    クエリを実際に実行せずスキャンバイト数を見積もる。
    上限超過の場合は HTTP 402 を返す。
    """
    job_config = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
    job = client.query(sql, job_config=job_config)
    estimated = job.total_bytes_processed

    if estimated > settings.bq_max_bytes_billed:
        gb = estimated / 1024**3
        limit_gb = settings.bq_max_bytes_billed / 1024**3
        raise HTTPException(
            status_code=402,
            detail=(
                f"クエリが {gb:.1f} GB をスキャンします（上限 {limit_gb:.0f} GB）。"
                " クエリを絞り込んでください。"
            ),
        )

    return estimated

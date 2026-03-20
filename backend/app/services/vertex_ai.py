import json
from collections.abc import Generator

import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig

from app.config import settings
from app.utils.token_budget import truncate_rows

vertexai.init(project=settings.gcp_project_id, location=settings.gcp_location)

_SYSTEM_PROMPT = """あなたはデータアナリストです。
BigQuery から取得したデータを日本語で分析・要約してください。

回答の構成:
1. **主なインサイト** (3〜5点、箇条書き)
2. **注目すべき傾向や異常値**
3. **考察・次のステップ提案**

データの数値は具体的に引用し、簡潔に答えてください。"""


def stream_analysis(question: str, sql: str, rows: list[dict], context: str = "") -> Generator[str, None, None]:
    """
    Gemini にデータを渡し、分析テキストをストリーミングで yield する。
    """
    truncated = truncate_rows(rows)
    data_json = json.dumps(truncated, ensure_ascii=False, indent=2)

    user_message = f"""## 質問
{question}

## 実行した SQL
```sql
{sql}
```

## クエリ結果（{len(truncated)} 行 / 全 {len(rows)} 行）
```json
{data_json}
```
{f"## 追加コンテキスト\n{context}" if context else ""}

上記のデータを分析・要約してください。"""

    model = GenerativeModel(
        settings.gemini_model,
        system_instruction=_SYSTEM_PROMPT,
    )
    generation_config = GenerationConfig(
        temperature=0.3,
        max_output_tokens=1024,
    )

    response = model.generate_content(
        user_message,
        generation_config=generation_config,
        stream=True,
    )

    for chunk in response:
        if chunk.text:
            yield chunk.text

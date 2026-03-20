import json

MAX_CHARS = 24_000  # Gemini Flash の入力に余裕を持たせた上限


def truncate_rows(rows: list[dict], max_chars: int = MAX_CHARS) -> list[dict]:
    """
    行リストを JSON 文字数ベースで切り詰め、Gemini のコンテキストに収める。
    """
    result: list[dict] = []
    total = 0
    for row in rows:
        chunk = json.dumps(row, ensure_ascii=False)
        if total + len(chunk) > max_chars:
            break
        result.append(row)
        total += len(chunk)
    return result

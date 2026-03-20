"""
NL → SQL 変換モジュール。
MVP: テンプレートベースのマッチングで安全に SQL を生成する。
"""
from __future__ import annotations

import re

# (パターン正規表現, SQL テンプレート)
# テンプレート内の {limit} は呼び出し側が埋める
_TEMPLATES: list[tuple[str, str]] = [
    (
        r"コミット数.*(多い|上位|ランキング|トップ)|top.*commit",
        """SELECT
  repo_name,
  COUNT(*) AS commit_count
FROM `bigquery-public-data.github_repos.commits`
WHERE repo_name IS NOT NULL
GROUP BY repo_name
ORDER BY commit_count DESC
LIMIT {limit}""",
    ),
    (
        r"言語.*(分布|割合|比率|内訳)|language.*distribution",
        """SELECT
  lang.name AS language,
  COUNT(DISTINCT repo_name) AS repo_count
FROM `bigquery-public-data.github_repos.languages`,
  UNNEST(language) AS lang
GROUP BY language
ORDER BY repo_count DESC
LIMIT {limit}""",
    ),
    (
        r"ライセンス.*(分布|割合|比率|内訳)|license.*distribution",
        """SELECT
  license,
  COUNT(*) AS repo_count
FROM `bigquery-public-data.github_repos.licenses`
WHERE license IS NOT NULL
GROUP BY license
ORDER BY repo_count DESC
LIMIT {limit}""",
    ),
    (
        r"月別|月ごと|月次|monthly.*commit",
        """SELECT
  FORMAT_TIMESTAMP('%Y-%m', TIMESTAMP_SECONDS(author.time_sec)) AS month,
  COUNT(*) AS commit_count
FROM `bigquery-public-data.github_repos.commits`
WHERE author.time_sec > UNIX_SECONDS(TIMESTAMP('2020-01-01'))
  AND author.time_sec < UNIX_SECONDS(CURRENT_TIMESTAMP())
GROUP BY month
ORDER BY month
LIMIT {limit}""",
    ),
    (
        r"年別|年ごと|年次|yearly.*commit",
        """SELECT
  EXTRACT(YEAR FROM TIMESTAMP_SECONDS(author.time_sec)) AS year,
  COUNT(*) AS commit_count
FROM `bigquery-public-data.github_repos.commits`
WHERE author.time_sec > UNIX_SECONDS(TIMESTAMP('2010-01-01'))
  AND author.time_sec < UNIX_SECONDS(CURRENT_TIMESTAMP())
GROUP BY year
ORDER BY year
LIMIT {limit}""",
    ),
    (
        r"アクティブ.*(作者|著者|コントリビュータ)|active.*author",
        """SELECT
  author.name AS author_name,
  COUNT(*) AS commit_count
FROM `bigquery-public-data.github_repos.commits`
WHERE author.name IS NOT NULL
GROUP BY author_name
ORDER BY commit_count DESC
LIMIT {limit}""",
    ),
]


def match_template(question: str, limit: int = 100) -> str | None:
    """
    質問文をテンプレートとマッチングし、SQL を返す。
    マッチしない場合は None。
    """
    lower = question.lower()
    for pattern, template in _TEMPLATES:
        if re.search(pattern, lower):
            return template.format(limit=limit)
    return None


def available_templates() -> list[str]:
    return [pattern for pattern, _ in _TEMPLATES]

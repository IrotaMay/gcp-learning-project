# CLAUDE.md

このファイルは Claude Code がこのリポジトリで作業する際の指針。

---

## プロジェクト概要

BigQuery 公開データセット (`bigquery-public-data.github_repos`) を自然言語で問い合わせ、
Vertex AI (Gemini 1.5 Flash) が分析・要約し、Next.js でグラフ表示するフルスタックアプリ。

- **backend/** — Python 3.11+ / FastAPI
- **frontend/** — TypeScript / Next.js 15 (App Router)

---

## コマンドリファレンス

### バックエンド

```bash
# 依存インストール
cd backend && pip install -e ".[dev]"

# 開発サーバー起動（ホットリロード）
uvicorn app.main:app --reload --port 8000

# テスト実行
pytest

# 型チェック
pyright app/

# リント／フォーマット（ruff を使う場合）
ruff check app/
ruff format app/
```

### フロントエンド

```bash
# 依存インストール
cd frontend && npm install

# 開発サーバー起動
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev

# ビルド（本番）
npm run build

# 型チェック
npx tsc --noEmit
```

### Docker Compose（ローカル一括起動）

```bash
# 初回 or Dockerfile 変更後
docker compose up --build

# 通常起動
docker compose up

# バックグラウンド
docker compose up -d

# ログ確認
docker compose logs -f backend
```

### GCP 認証

```bash
# ローカル開発用 ADC
gcloud auth application-default login

# プロジェクト設定
gcloud config set project YOUR_PROJECT_ID
```

---

## Python コーディング規約

### 基本方針

- **Python 3.11+ の構文を使う**: `list[str]`、`str | None`、`match` 文など。`from __future__ import annotations` は不要。
- **型ヒントは必須**: すべての関数引数・戻り値に付ける。`Any` は使わない。
- **Pydantic v2 モデル**: リクエスト・レスポンスの入出力は必ず Pydantic モデルで定義する。`dict` をそのまま返さない。

### インポート順

```python
# 1. 標準ライブラリ
import json
import time
from collections.abc import Generator

# 2. サードパーティ
from fastapi import APIRouter, HTTPException
from google.cloud import bigquery

# 3. ローカル（app.* 以下）
from app.config import settings
from app.models.response import QueryResponse
```

### 命名規則

| 対象 | 規則 | 例 |
|------|------|----|
| モジュールレベルの定数 | `UPPER_SNAKE_CASE` | `MAX_CHARS = 24_000` |
| プライベート関数・変数 | 先頭 `_` | `_serialize_value()` |
| Pydantic モデル | `PascalCase` | `QueryRequest` |
| FastAPI ルーター | モジュールトップに `router = APIRouter(prefix="/api")` |  |
| サービスクラス | `XxxService` | `BigQueryService` |

### サービス層のルール

- **BigQuery クエリは必ず `dry_run()` を通す**。`cost_guard.dry_run()` を呼ばずにクエリを実行しない。
- **`SELECT *` 禁止**。必要なカラムのみ列挙する。
- **`LIMIT` 必須**。SQL テンプレートには常に `LIMIT {limit}` を含める。
- **Gemini へ渡す行は `token_budget.truncate_rows()` を通す**。生の `rows` をそのまま渡さない。

```python
# Good
truncated = truncate_rows(rows)
stream_analysis(question, sql, truncated)

# Bad — コンテキスト超過のリスク
stream_analysis(question, sql, rows)
```

### エラーハンドリング

- FastAPI ルーター内では `HTTPException` を使う。サービス層では raise せず、呼び出し元（ルーター）に委ねる。
- コスト超過は `402`、バリデーションエラーは `422`、予期しないエラーは `500`。
- 広い `except Exception` はログを出してから再 raise するか、上位に伝播させる。

```python
# Good — サービス層はビジネス例外を使う
class CostLimitExceeded(Exception):
    def __init__(self, estimated_gb: float): ...

# Good — ルーター層で HTTP に変換
try:
    result = service.run_query(sql)
except CostLimitExceeded as e:
    raise HTTPException(status_code=402, detail=str(e))
```

### ストリーミング

- `StreamingResponse` + `text/event-stream` を使う（`sse-starlette` ではなく直接 `StreamingResponse`）。
- SSE のペイロードは常に `json.dumps(..., ensure_ascii=False)` でシリアライズする。
- ストリームの終端は `{"done": true}` で明示する。

---

## TypeScript / Next.js コーディング規約

### 基本方針

- **`"use client"` は最小限**: データフェッチのロジックは `hooks/` に閉じ込め、コンポーネントは表示に専念させる。
- **型は `types/index.ts` で一元管理**: バックエンドの Pydantic モデルと対応させる。`any` は使わない。
- **SSE は `EventSource` ではなく `fetch` + `ReadableStream`**: `EventSource` は POST 非対応のため。

### コンポーネント設計

- 1ファイル1コンポーネント、`components/` 直下に置く。
- Props 型はコンポーネントファイル内に `interface Props` として定義する。
- `useEffect` の依存配列を `// eslint-disable-line` で抑制する場合はコメントで理由を書く。

### API 呼び出し

- バックエンドとの通信は `lib/api-client.ts` に集約する。コンポーネントから `fetch` を直接呼ばない。
- `NEXT_PUBLIC_API_URL` 環境変数で向き先を切り替える。ハードコードしない。

---

## アーキテクチャ上の制約

### やってはいけないこと

| 禁止事項 | 理由 |
|----------|------|
| フロントエンドから GCP API を直接呼ぶ | 認証情報がブラウザに露出する |
| `SELECT *` や `LIMIT` なしのクエリ | `commits` テーブルは 5TB超。予期しない課金が発生する |
| `contents` テーブルへのフルスキャン | 数百 GB になりうる。使う場合は `id` での絞り込み必須 |
| `dry_run()` をバイパスしたクエリ実行 | コスト制御の根幹。省略不可 |
| Gemini に全行を送信 | コンテキスト超過・レイテンシ増大。`truncate_rows()` を必ず通す |
| JSON キーファイルをコードにハードコード | ADC または Workload Identity を使う |

### 新しい BigQuery クエリを追加するとき

1. `backend/app/services/nl_to_sql.py` の `_TEMPLATES` にタプルを追加する
2. パターンは日本語・英語両方の正規表現を書く（例: `r"月別|monthly"`)
3. SQL は必ず `LIMIT {limit}` を末尾に含める
4. 追加後に dry-run で実際のスキャンバイトを確認する

### 新しい API エンドポイントを追加するとき

1. `backend/app/routers/` に新しいファイルを作る
2. `backend/app/main.py` で `app.include_router()` を追加する
3. リクエスト・レスポンスは `backend/app/models/` に Pydantic モデルを定義する
4. `frontend/src/lib/api-client.ts` に対応するクライアント関数を追加する
5. `frontend/src/types/index.ts` に対応する TypeScript 型を追加する

---

## 環境変数

`backend/.env` に設定する（`.env.example` を参照）。

| 変数名 | 必須 | 説明 |
|--------|------|------|
| `GCP_PROJECT_ID` | ✅ | GCP プロジェクト ID |
| `GCP_LOCATION` | — | Vertex AI リージョン（デフォルト: `us-central1`） |
| `BQ_MAX_BYTES_BILLED` | — | BigQuery スキャン上限バイト数（デフォルト: 10GB） |
| `GEMINI_MODEL` | — | Gemini モデル名（デフォルト: `gemini-1.5-flash-002`） |
| `CORS_ORIGINS` | — | CORS 許可オリジン（デフォルト: `http://localhost:3000`） |

フロントエンド側は `NEXT_PUBLIC_API_URL` のみ（デフォルト: `http://localhost:8000`）。

---

## よくある作業パターン

### SQL テンプレートを追加する

```python
# backend/app/services/nl_to_sql.py の _TEMPLATES に追記
(
    r"拡張子|ファイルタイプ|file.*type",
    """SELECT
  REGEXP_EXTRACT(path, r'\\.([^.]+)$') AS extension,
  COUNT(*) AS file_count
FROM `bigquery-public-data.github_repos.files`
WHERE path IS NOT NULL
GROUP BY extension
ORDER BY file_count DESC
LIMIT {limit}""",
),
```

### 新しいグラフ種類を追加する

1. `frontend/src/types/index.ts` の `ChartType` に追加
2. `frontend/src/components/ChartView.tsx` に分岐を追加
3. `frontend/src/components/QueryPanel.tsx` のラジオボタンに追加
4. バックエンドの `QueryRequest` の `Literal` に追加

### Gemini のシステムプロンプトを変更する

`backend/app/services/vertex_ai.py` の `_SYSTEM_PROMPT` を編集する。
`temperature` は現在 `0.3`（分析用途なので低め）。創造的な出力が必要な場合のみ上げる。

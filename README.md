# GitHub Analytics — BigQuery × Vertex AI

BigQuery の公開データセット（`bigquery-public-data.github_repos`）を自然言語で問い合わせ、Vertex AI (Gemini) がその結果を分析・要約し、Next.js でグラフ表示するフルスタックアプリ。

## 目的

- **BigQuery 公開データの探索**: GitHub の数十億件のコミット・言語・ライセンス情報を SQL なしで分析
- **AI による自動インサイト生成**: クエリ結果を Gemini Flash がリアルタイムでストリーミング解説
- **コスト安全設計**: dry-run によるスキャンバイト事前チェックで意図しない課金を防止

---

## GCP 構成図

```mermaid
graph TB
    subgraph Browser["ブラウザ (Next.js :3000)"]
        QP[QueryPanel<br/>自然言語入力]
        CV[ChartView<br/>Recharts グラフ]
        AS[AISummary<br/>ストリーミング表示]
        SP[SqlPreview<br/>生成 SQL / コスト]
    end

    subgraph CloudRun_FE["Cloud Run — Frontend"]
        Next["Next.js 15<br/>(App Router)"]
    end

    subgraph CloudRun_BE["Cloud Run — Backend"]
        FA["FastAPI"]
        subgraph Routers["Routers"]
            R1["POST /api/query"]
            R2["POST /api/analyze<br/>(SSE)"]
            R3["GET  /api/schema"]
        end
        subgraph Services["Services"]
            NL["nl_to_sql<br/>NL→SQL テンプレート変換"]
            BQS["BigQueryService<br/>dry-run + クエリ実行"]
            VAI["VertexAIService<br/>Gemini ストリーミング"]
        end
        subgraph Utils["Utils"]
            CG["cost_guard<br/>10GB 上限チェック"]
            TB["token_budget<br/>行数切り詰め (24K chars)"]
        end
    end

    subgraph GCP_Data["GCP — Data & AI"]
        BQ["BigQuery<br/>bigquery-public-data<br/>.github_repos"]
        VAIP["Vertex AI<br/>Gemini 1.5 Flash"]
        IAM["IAM<br/>Service Account"]
    end

    subgraph PublicDataset["BigQuery Public Dataset"]
        T1["commits (~21億行)"]
        T2["files (~22億行)"]
        T3["languages (~5千万行)"]
        T4["licenses (~3千万行)"]
        T5["contents (~1.5億行)"]
    end

    QP -->|"REST POST"| R1
    QP -->|"REST POST"| R2
    CV -.->|"描画"| Browser
    AS -.->|"SSE token"| Browser

    Next -->|"Rewrite /api/*"| FA
    R1 --> NL --> BQS
    R2 --> VAI
    BQS --> CG
    VAI --> TB

    BQS -->|"SQL (dry-run→実行)"| BQ
    VAI -->|"generate_content (stream)"| VAIP
    BQ --- T1 & T2 & T3 & T4 & T5

    IAM -->|"ADC / Workload Identity"| BQ
    IAM -->|"ADC / Workload Identity"| VAIP

    style Browser fill:#dbeafe,stroke:#93c5fd
    style CloudRun_BE fill:#dcfce7,stroke:#86efac
    style CloudRun_FE fill:#f0fdf4,stroke:#bbf7d0
    style GCP_Data fill:#fef9c3,stroke:#fde047
    style PublicDataset fill:#fff7ed,stroke:#fed7aa
```

### データフロー

```mermaid
sequenceDiagram
    actor User
    participant FE as Next.js
    participant BE as FastAPI
    participant BQ as BigQuery
    participant AI as Vertex AI (Gemini)

    User->>FE: 自然言語で質問入力
    FE->>BE: POST /api/query
    BE->>BE: NL→SQL テンプレート変換
    BE->>BQ: dry-run (バイト数見積もり)
    BQ-->>BE: estimated_bytes
    alt 10GB 超
        BE-->>FE: 402 エラー
    else OK
        BE->>BQ: クエリ実行
        BQ-->>BE: 結果行 (JSON)
        BE-->>FE: QueryResponse (chart_config 含む)
        FE->>FE: Recharts でグラフ即時描画
        FE->>BE: POST /api/analyze (SSE接続)
        BE->>AI: generate_content(stream=True)
        loop ストリーミング
            AI-->>BE: テキストチャンク
            BE-->>FE: data: {"token": "..."}
            FE->>FE: AISummary に逐次追記
        end
        BE-->>FE: data: {"done": true}
    end
```

---

## ディレクトリ構成

```
gcp-work/
├── backend/                        # Python / FastAPI
│   ├── app/
│   │   ├── main.py                 # FastAPI アプリ + CORS + ルーター登録
│   │   ├── config.py               # 環境変数設定 (pydantic-settings)
│   │   ├── routers/
│   │   │   ├── query.py            # POST /api/query
│   │   │   ├── analyze.py          # POST /api/analyze (SSE)
│   │   │   └── schema.py           # GET  /api/schema
│   │   ├── services/
│   │   │   ├── bigquery.py         # BigQuery クライアント・クエリ実行・スキーマ取得
│   │   │   ├── vertex_ai.py        # Gemini Flash ストリーミング呼び出し
│   │   │   └── nl_to_sql.py        # 自然言語 → SQL テンプレート変換 (6パターン)
│   │   ├── models/
│   │   │   ├── request.py          # リクエスト Pydantic モデル
│   │   │   └── response.py         # レスポンス Pydantic モデル
│   │   └── utils/
│   │       ├── cost_guard.py       # BigQuery dry-run + 10GB 上限チェック
│   │       └── token_budget.py     # Gemini へ渡す行を 24,000 文字以内に切り詰め
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── .env.example
│
├── frontend/                       # TypeScript / Next.js 15
│   └── src/
│       ├── app/
│       │   ├── page.tsx            # メインページ (グラフ + AI要約)
│       │   ├── layout.tsx
│       │   └── globals.css
│       ├── components/
│       │   ├── QueryPanel.tsx      # 自然言語入力 + サンプルクエリ集
│       │   ├── ChartView.tsx       # bar / line / pie / table を Recharts で描画
│       │   ├── AISummary.tsx       # SSE トークンを逐次追記して表示
│       │   └── SqlPreview.tsx      # 生成 SQL・スキャン GB・実行 ms を表示
│       ├── hooks/
│       │   ├── useQuery.ts         # POST /api/query の状態管理
│       │   └── useAnalyze.ts       # SSE 接続・AbortController でキャンセル対応
│       ├── lib/
│       │   └── api-client.ts       # fetch ラッパー・SSE ストリーム処理
│       └── types/
│           └── index.ts            # 共有 TypeScript 型定義
│
└── docker-compose.yml              # ローカル一括起動
```

---

## 主要ファイルの役割

### バックエンド

| ファイル | 役割 |
|----------|------|
| `app/services/bigquery.py` | BigQuery クライアントのラッパー。dry-run でコスト確認後にクエリ実行し、Recharts 用の `chart_config` を自動生成する |
| `app/services/vertex_ai.py` | Gemini 1.5 Flash を `stream=True` で呼び出し、分析テキストを Generator で yield する |
| `app/services/nl_to_sql.py` | 正規表現ベースで自然言語を 6 種の SQL テンプレートにマッチング。SQL インジェクションリスクをゼロにする |
| `app/utils/cost_guard.py` | `dry_run=True` でスキャンバイトを見積もり、`BQ_MAX_BYTES_BILLED`（デフォルト 10 GB）超過時に HTTP 402 を返す |
| `app/utils/token_budget.py` | Gemini のコンテキスト超過を防ぐため、送信行数を 24,000 文字以内に切り詰める |
| `app/routers/analyze.py` | `StreamingResponse` + `text/event-stream` で SSE を実装。nginx 通過のため `X-Accel-Buffering: no` を付与 |

### フロントエンド

| ファイル | 役割 |
|----------|------|
| `hooks/useAnalyze.ts` | SSE 接続を管理。`AbortController` でコンポーネント破棄・再クエリ時に前回ストリームをキャンセル |
| `components/ChartView.tsx` | `chart_type` に応じて Recharts の BarChart / LineChart / PieChart / テーブルを切り替え |
| `components/AISummary.tsx` | ストリーミングテキストを `useState` で逐次追記し、カーソルアニメーションで進行を可視化 |
| `lib/api-client.ts` | Fetch API で SSE を手動パース（`EventSource` は POST 非対応のため `fetch` + `ReadableStream` で実装） |

---

## セットアップ

### 前提条件

- Python 3.11+
- Node.js 22+
- [gcloud CLI](https://cloud.google.com/sdk/docs/install) インストール済み
- GCP プロジェクトで以下の API が有効化済み
  - BigQuery API
  - Vertex AI API

### 必要な IAM ロール

```bash
# 自分のアカウント or サービスアカウントに付与
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="user:your@email.com" \
  --role="roles/bigquery.jobUser"

gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="user:your@email.com" \
  --role="roles/aiplatform.user"
```

### ローカル開発

```bash
# 1. GCP 認証
gcloud auth application-default login

# 2. 環境変数の設定
cp backend/.env.example backend/.env
# backend/.env を編集して GCP_PROJECT_ID を設定

# 3. バックエンド起動
cd backend
pip install -e .
uvicorn app.main:app --reload --port 8000

# 4. フロントエンド起動（別ターミナル）
cd frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

→ `http://localhost:3000` でアクセス

### Docker Compose で一括起動

```bash
# backend/.env を設定後
docker compose up --build
```

### 動作確認

```bash
# ヘルスチェック
curl http://localhost:8000/health

# テーブルスキーマ確認
curl http://localhost:8000/api/schema

# クエリ実行
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"question": "言語の分布", "chart_type": "bar"}'
```

---

## 環境変数

| 変数名 | デフォルト | 説明 |
|--------|-----------|------|
| `GCP_PROJECT_ID` | *必須* | GCP プロジェクト ID |
| `GCP_LOCATION` | `us-central1` | Vertex AI のリージョン |
| `BQ_MAX_BYTES_BILLED` | `10737418240` | BigQuery スキャン上限バイト数 (10 GB) |
| `GEMINI_MODEL` | `gemini-1.5-flash-002` | 使用する Gemini モデル |
| `CORS_ORIGINS` | `http://localhost:3000` | CORS 許可オリジン |

---

## 対応クエリパターン

| 入力例 | 使用テーブル |
|--------|-------------|
| コミット数が多いリポジトリ TOP10 | `commits` |
| 言語の分布 | `languages` |
| ライセンスの分布 | `licenses` |
| 月別コミット数の推移 | `commits` |
| 年別コミット数の推移 | `commits` |
| アクティブな作者ランキング | `commits` |

---

## 技術スタック

| レイヤー | 技術 |
|----------|------|
| Frontend | Next.js 15, React 19, Recharts, Tailwind CSS 4, TypeScript |
| Backend | FastAPI, Python 3.11+, Pydantic v2, sse-starlette |
| GCP | BigQuery (`bigquery-public-data.github_repos`), Vertex AI (Gemini 1.5 Flash) |
| 認証 | Application Default Credentials (ローカル) / Workload Identity (Cloud Run) |
| コンテナ | Docker, Docker Compose |

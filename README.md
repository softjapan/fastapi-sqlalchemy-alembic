# FastAPI + SQLAlchemy 2.x + Alembic — CRUD スターター

**FastAPI**・**SQLAlchemy 2.x**・**Alembic** を使った非同期 REST API の本番品質リファレンス実装です。学習リソースおよび実プロジェクトの出発点として設計されており、すべてのアーキテクチャ上の判断には明確な理由があります。

## 技術スタック

| レイヤー | ライブラリ | バージョン |
|---|---|---|
| Web フレームワーク | [FastAPI](https://fastapi.tiangolo.com) | ≥ 0.115 |
| ORM | [SQLAlchemy](https://www.sqlalchemy.org)（非同期） | ≥ 2.0 |
| マイグレーション | [Alembic](https://alembic.sqlalchemy.org) | ≥ 1.13 |
| バリデーション | [Pydantic v2](https://docs.pydantic.dev) | ≥ 2.0 |
| 設定管理 | [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) | ≥ 2.0 |
| データベース（開発用） | SQLite + [aiosqlite](https://github.com/omnilib/aiosqlite) | — |
| パッケージマネージャー | [uv](https://docs.astral.sh/uv/) | — |

**PostgreSQL** への切り替えは1行の変更で完了します — [データベースの切り替え](#データベースの切り替え) を参照してください。

---

## プロジェクト構成

```
.
├── app/
│   ├── config.py              # pydantic-settings による設定（.env → 型付き設定）
│   ├── main.py                # FastAPI アプリファクトリ + lifespan
│   ├── database/
│   │   ├── engine.py          # 非同期エンジン + セッションファクトリ
│   │   └── deps.py            # get_db() dependency + DbSession 型エイリアス
│   ├── models/
│   │   ├── base.py            # DeclarativeBase
│   │   ├── item.py            # Item ORM モデル（SQLAlchemy 2.x Mapped スタイル）
│   │   └── __init__.py        # Base + 全モデルの再エクスポート（Alembic に必須）
│   ├── repositories/
│   │   └── item_repository.py # DB アクセス層（create / read / update / patch / delete）
│   ├── routers/
│   │   └── items.py           # CRUD ルートハンドラ
│   └── schemas/
│       └── item.py            # Pydantic スキーマ（Create / Update / Patch / Response）
├── migrations/
│   ├── env.py                 # Alembic 非同期ブリッジ（asyncio.run + connection.run_sync）
│   ├── script.py.mako
│   └── versions/              # 自動生成されたマイグレーションファイル
├── tests/
│   └── test_items.py          # 非同期統合テスト（インメモリ SQLite）
├── alembic.ini
├── pyproject.toml
└── .env.example
```

---

## クイックスタート

### 前提条件

- Python 3.13 以上
- [uv](https://docs.astral.sh/uv/getting-started/installation/)

### セットアップ

```bash
git clone https://github.com/your-org/sqlalchemy-alembic.git
cd sqlalchemy-alembic

# 依存関係をインストール
uv sync --group dev

# 環境設定
cp .env.example .env
```

### データベースマイグレーションの実行

```bash
uv run alembic upgrade head
```

### 開発サーバーの起動

```bash
uv run uvicorn app.main:app --reload --port 8000
```

**http://localhost:8000/docs** を開くと Swagger UI が表示されます。

---

## API リファレンス

ベースパス: `/api/v1`

| メソッド | パス | 説明 |
|---|---|---|
| `GET` | `/items/` | アイテム一覧（`skip` / `limit` によるページング対応） |
| `GET` | `/items/{id}` | ID でアイテムを取得 |
| `POST` | `/items/` | アイテムを作成 → `201 Created` |
| `PUT` | `/items/{id}` | 全フィールドを更新（完全置換） |
| `PATCH` | `/items/{id}` | 部分更新（送信したフィールドのみ更新） |
| `DELETE` | `/items/{id}` | アイテムを削除 → `204 No Content` |

### 例: アイテムの作成

```bash
curl -X POST http://localhost:8000/api/v1/items/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Widget", "location": "Tokyo", "price": "9.99"}'
```

```json
{
  "id": 1,
  "name": "Widget",
  "description": null,
  "location": "Tokyo",
  "price": "9.99",
  "created_at": "2026-06-16T10:00:00Z",
  "updated_at": "2026-06-16T10:00:00Z"
}
```

### 例: 部分更新（PATCH）

送信したフィールドのみ更新され、他のフィールドはそのまま維持されます。

```bash
curl -X PATCH http://localhost:8000/api/v1/items/1 \
  -H "Content-Type: application/json" \
  -d '{"price": "14.99"}'
```

---

## Alembic の使い方

### マイグレーション状態の確認

```bash
uv run alembic current     # 適用済みリビジョンを表示。"(head)" = 最新状態
uv run alembic history     # 全リビジョン履歴を表示
```

### カラム追加の例（典型的なワークフロー）

1. `app/models/item.py` の ORM モデルを編集する
2. マイグレーションを生成する（DB が `head` にある状態で実行すること）:

```bash
uv run alembic revision --autogenerate -m "add_stock_to_items"
```

3. `migrations/versions/` 内に生成されたファイルを確認する
4. 適用する:

```bash
uv run alembic upgrade head
```

5. 必要に応じてロールバックする:

```bash
uv run alembic downgrade -1
```

> **注意:** `alembic revision --autogenerate` の前に必ず `alembic current` で状態を確認してください。DB が `(head)` でない場合、*"Target database is not up to date"* エラーが発生します。

---

## テストの実行

テストは**インメモリ SQLite** を使用するため、外部サービスは不要です。

```bash
uv run pytest tests/ -v
```

---

## 主要な設計判断

### 非同期 SQLAlchemy

FastAPI は asyncio ベースで動作します。`AsyncSession` + `create_async_engine` を使うことで、スレッドプールの回避策が不要になり、真の I/O 並行性が得られます。

```python
# engine.py
engine = create_async_engine(settings.database_url, echo=settings.debug)
AsyncSessionLocal = async_sessionmaker(bind=engine, expire_on_commit=False)
```

`expire_on_commit=False` は非同期コンテキストで必須の設定です。これを省略すると、`session.commit()` 後に ORM 属性へアクセスした際に `MissingGreenlet` エラーが発生します（非同期では遅延ロードが禁止されているため）。

### リクエスト単位のトランザクション管理（Unit of Work）

`get_db()` がトランザクションのライフサイクルを管理します。ルートハンドラは `session.commit()` を直接呼び出しません — 正常終了時は dependency がコミットし、例外発生時は自動でロールバックします。

```python
# deps.py
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

### Repository 内の flush() + refresh()

`session.flush()` はトランザクションを維持したまま SQL を DB へ送信し、サーバー生成値（`id` やタイムスタンプ）を確定させます。続いて `session.refresh()` で行を再読み込みし、`server_default` の値をオブジェクトに反映させます。

### Alembic 非同期ブリッジ

Alembic のマイグレーションランナーは同期処理です。`migrations/env.py` 内のブリッジが非同期エンジンと接続します。

```python
async def run_async_migrations():
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
```

`render_as_batch=True` も設定しており、`ALTER COLUMN` をネイティブサポートしない SQLite に対応しています。

---

## データベースの切り替え

**PostgreSQL** を使用するには:

1. ドライバーを交換する:

```bash
uv remove aiosqlite
uv add asyncpg
```

2. `.env` を更新する:

```env
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/mydb
```

3. `migrations/env.py` から `render_as_batch=True` を削除する（PostgreSQL では不要）

4. 通常通りマイグレーションを適用する:

```bash
uv run alembic upgrade head
```

ORM モデル、スキーマ、Repository、ルートは**一切変更不要**です。

---

## ライセンス

MIT

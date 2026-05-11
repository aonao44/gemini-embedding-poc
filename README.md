# Drawing Similarity Search PoC

> Gemini Embedding で図面画像をベクトル化し、類似する図面を即座に検索する Python PoC

## 何を解決するか

製造業・部品メーカーの現場では、過去に作った図面が数千枚〜数万枚規模で蓄積される一方、「品番が分からないと探せない」「似た図面があったはずだが見つからない」という課題が常態化しています。

本 PoC は図面画像そのものをマルチモーダル Embedding でベクトル化し、見た目が似ている図面を即座に引き当てる検索体験を提供します。テキストメタデータに依存せず、画像の特徴量で類似度を計算するため、品番・型番が未確定の段階でも検索できます。

## デモシナリオ

このリポジトリでは **ゴム部品の汎用サンプル図**（オイルシール / ダイヤフラム / エッジトリム / グロメット / ブーツ / パッキン 等）を同梱しており、クローン直後から動作確認できます。実案件ではこのサンプルを自社図面データに差し替えるだけで、同じ仕組みがそのまま使えます。

## 主要機能

- 図面画像（PNG / JPEG / PDF）を Gemini Embedding API でマルチモーダルにベクトル化
- ChromaDB（コサイン類似度・永続化）へのベクトル登録と検索
- Streamlit 製の検索 UI：参照図面と類似候補をサイドバイサイドで比較
- 上位 3 / 5 / 10 件の表示切り替え、選択した候補を拡大表示で再比較
- アップロード画像 / 既に登録済みの図面、どちらでも参照図面として検索可能
- ファイル名からの製品名・板厚メタデータ自動抽出、登録一覧のグリッド表示
- サンプルフォルダから一括再登録 / DB 全削除 などの管理操作
- PDF は PyMuPDF で先頭ページを画像化してプレビュー生成

## 技術スタック

- Python 3.10+ / Streamlit 1.44+
- Google Generative AI SDK（`google-genai`） — `gemini-embedding-2-preview`
- ChromaDB 1.0+（永続化ベクトルストア、HNSW + cosine）
- Pillow（画像検証） / PyMuPDF（PDF プレビュー） / python-dotenv
- pytest（ユニットテスト）

## アーキテクチャ

UI / ユースケース / 外部サービス連携を分離した小さなレイヤー構成です。Embedding モデルやベクトル DB を差し替えやすい責務分割を意識しています。

- `app.py` — Streamlit エントリポイント
- `src/drawing_poc/ui.py` — Streamlit 画面構築（登録タブ / 検索タブ / 比較ビュー）
- `src/drawing_poc/service.py` — 登録・検索ユースケースのオーケストレーション
- `src/drawing_poc/embedding.py` — Gemini Embedding API のラッパー
- `src/drawing_poc/vector_store.py` — ChromaDB へのコサイン類似度検索
- `src/drawing_poc/files.py` — ファイル保存・MIME 検証・PDF プレビュー生成
- `src/drawing_poc/metadata.py` — ファイル名からの製品名・板厚抽出
- `src/drawing_poc/config.py` — 環境設定 / シードディレクトリ解決
- `data/chroma/`・`data/uploads/` — ベクトル DB と画像の永続化先（実行時生成）
- `tests/` — サービス・メタデータ・リセット動作の pytest ケース
- `docs/` — 要件定義・テスト計画・評価レポート等の設計ドキュメント

## セットアップ

```bash
# 1. 仮想環境を作成
python3 -m venv .venv
source .venv/bin/activate

# 2. 依存関係をインストール
pip install -e .[dev]

# 3. .env に Gemini API キーを設定
echo "GEMINI_API_KEY=your_api_key_here" > .env

# 4. 起動
streamlit run app.py
```

初回はアプリ画面の「サンプルデータをDBに反映」ボタンで `サンプルデータ_図面/` を一括登録できます。

## テスト

```bash
pytest
```

`tests/` 配下にサービス層・メタデータ抽出・リセット動作のユニットテストを用意しています。

## 想定ユースケース

- 製造業の図面管理・過去資産の再活用
- 部品メーカーでの類似品照会・見積もり時の参考図面探索
- 設計部門の重複設計検知、品番未確定段階での図面引き当て
- 図面アーカイブからの「形が似たもの」検索 UX のプロトタイプ

## 拡張ポイント

- 自社図面データへの差し替え（`サンプルデータ_図面/` を置き換え）
- 別 Embedding モデルへの切り替え（`config.py` の `embedding_model`）
- 別ベクトル DB（pgvector / Qdrant / Pinecone 等）への移行は `vector_store.py` を差し替えるだけ
- フィルタ条件（板厚・カテゴリ等）の追加はメタデータ層に閉じる

## ライセンス

MIT

## 作者

[aonao44](https://github.com/aonao44)

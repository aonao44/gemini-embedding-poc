# 類似図面検索 PoC

Gemini Embedding 2 と ChromaDB を使って、工業図面の類似検索を行う PoC です。Streamlit 上で図面登録、検索、参照図面と候補図面の視覚比較を行えます。

## 技術スタック

- Python 3.11
- Streamlit
- Google Gemini API `gemini-embedding-2-preview`
- ChromaDB
- Pillow
- pytest

## セットアップ

1. 仮想環境を作成します。
2. 依存関係をインストールします。
3. `.env` に `GEMINI_API_KEY` を設定します。

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

`.env.example`:

```env
GEMINI_API_KEY=your_api_key_here
```

## 起動

```bash
streamlit run app.py
```

## 主な機能

- サンプルデータを DB に反映
- 登録データの全削除
- PNG / JPEG / PDF の単体登録
- アップロード図面または登録済み図面を参照図面として類似検索
- `左: 参照図面 / 右: 類似候補一覧` の比較 UI
- 上位件数 `3 / 5 / 10` の切り替え

## プロジェクト構成

- `app.py`: Streamlit 起動エントリポイント
- `src/drawing_poc/`: アプリケーション本体
- `src/drawing_poc/ui.py`: 画面 UI
- `src/drawing_poc/embedding.py`: Gemini Embedding 呼び出し
- `src/drawing_poc/service.py`: 登録・検索ユースケース
- `src/drawing_poc/vector_store.py`: ChromaDB 連携
- `tests/`: ユニットテスト
- `data/chroma/`: ChromaDB 永続化先
- `data/uploads/`: アップロード・登録ファイル保存先
- `サンプルデータ_図面/`: 初期検証データ
- `検証用図面セット/`: カテゴリ別の目視評価用データ
- `調査/invalid_samples/`: 破損または不正形式のため除外したサンプル

## テスト

```bash
pytest
```

## レポート

- 検証結果レポートは `docs/gemini-embedding-2-evaluation-report.md` を参照してください
- テスト結果一覧は `docs/test-report.md` を参照してください

## サンプルデータについて

- 検証用サンプルは `サンプルデータ_図面/` を前提に読み込みます
- 初回利用時はアプリ起動後に `サンプルデータをDBに反映` を実行してください
- フォルダ名や配置を変更すると、サンプルデータを正しく読み込めない場合があります

## 制約

- `gemini-embedding-2-preview` は Public Preview 前提です
- 埋め込みは `gemini-embedding-2-preview` のみを使用します
- PDF 対応コードは含めていますが、手元データでは未検証です

# Gemini Embedding 2 画像類似検索 PoC レポート

## 1. 概要

本検証では `gemini-embedding-2-preview` を用いて、工業図面・ゴム製品図面の画像埋め込みが実用的に使えるかを確認した。  
結論として、**画像を直接埋め込み、類似図面を上位に寄せる用途で十分に利用可能**であることを確認した。

本検証のために、次の最小アプリを作成した。

- 図面画像を登録する
- 参照図面を選択またはアップロードする
- `gemini-embedding-2-preview` で画像をベクトル化する
- ベクトルDBで近い図面を検索する
- 参照図面と上位候補を同一画面で比較する

このアプリは、モデル評価のための検証用 UI であり、本レポートの主眼はアプリそのものではなく **`gemini-embedding-2-preview` の画像マッチング性能**にある。

## 2. 検証方法

- モデル: `gemini-embedding-2-preview`
- 対象データ: `サンプルデータ_図面/` 69件
- 入力形式: PNG / JPEG
- 検索方式: 参照画像を埋め込み、ChromaDB のコサイン類似検索で上位候補を取得

### 2.1 ベクトル化の流れ

本検証では `gemini-embedding-2-preview` を次の流れで使用した。

1. 参照図面画像を読み込む
2. 画像バイト列を `types.Part.from_bytes(data=..., mime_type=...)` に変換する
3. `client.models.embed_content(model=\"gemini-embedding-2-preview\", contents=[Part])` を実行する
4. 返却された 3072 次元ベクトルを取得する
5. そのベクトルを ChromaDB に保存、または検索クエリとして使用する

つまり、図面画像をそのまま `gemini-embedding-2-preview` に渡し、**直接ベクトル化できた**ことが本検証の前提である。

検証の途中で、まず以下を確認した。

- テキスト埋め込みが正常に返ること
- 実画像 1 枚の直接埋め込みが正常に返ること
- データセット全件調査でサンプル画像群に対して埋め込み処理が成立すること

この結果から、`gemini-embedding-2-preview` は少なくとも本検証条件下で **画像直接埋め込みに使用可能**と判断した。

## 3. 主要結果

### エッジトリム系

- 参照: `01_エッジトリムプラス_1.6mm.png`
- 1位: `02_エッジトリムプラス_3.2mm.png`
- スコア: `93.6%`
- 評価: 同系統・板厚違いが最上位に出ており良好
- 結果スクリーンショット: [e2e-edge-trim-viewport.png](/Users/naokiaoki/dev/PROJECT-Techtical/new-enbb-Poc-Techtical/e2e-edge-trim-viewport.png)

### オイルシール系

- 参照: `07_オイルシール_代表図面.jpg`
- 1位: `08_オイルシール_図1_断面図.jpg`
- スコア: `99.2%`
- 評価: 実質同系統図面が最上位。画像マッチング精度は高い
- 結果スクリーンショット: [e2e-oil-seal-viewport.png](/Users/naokiaoki/dev/PROJECT-Techtical/new-enbb-Poc-Techtical/e2e-oil-seal-viewport.png)

### グロメット系

- 参照: `20_グロメット_図1_斜視図.jpg`
- 1位: `21_グロメット_図2_断面図.jpg`
- 2位: `22_グロメット_図3.jpg`
- スコア: `89.0%`, `83.7%`
- 評価: 同カテゴリが上位に固まり、カテゴリ検索として成立
- 結果スクリーンショット: [e2e-grommet-viewport.png](/Users/naokiaoki/dev/PROJECT-Techtical/new-enbb-Poc-Techtical/e2e-grommet-viewport.png)

### ダイヤフラム系

- 参照: `05_ゴム製ダイヤフラム.jpg`
- 1位: `16_ダイヤフラム_NDP80.jpg`
- スコア: `83.1%`
- 評価: 1位は妥当。ただし下位には別カテゴリが混在し、改善余地あり
- 結果スクリーンショット: [e2e-diaphragm-viewport.png](/Users/naokiaoki/dev/PROJECT-Techtical/new-enbb-Poc-Techtical/e2e-diaphragm-viewport.png)

## 4. 評価

本検証から、`gemini-embedding-2-preview` は以下の用途に有効と判断できる。

- 同系統図面の近傍検索
- 板厚違い・派生違いを含む近縁図面の検索
- ゴム製品図面のカテゴリ単位でのマッチング

特に、エッジトリム、オイルシール、グロメットでは、人の目による判断と検索結果が概ね一致した。  
このため、**画像マッチング PoC としては成功寄り**であり、図面検索への適用可能性は高い。

## 5. 注意点

- スコアは「完全一致率」ではなく、埋め込み空間上の近さの指標である
- データ品質や図面の揃い方の影響を受ける
- ダイヤフラム系のように、カテゴリ内データが少ない場合は下位候補に異カテゴリが混ざることがある
- 今後は同一ドメイン内で別カテゴリ図面を増やし、異カテゴリ識別性能を追加検証する必要がある

## 6. 結論

以上の検証結果より、`gemini-embedding-2-preview` は **工業図面・ゴム製品図面の画像類似検索に利用可能**である。  
少なくとも PoC レベルでは、画像を直接埋め込んで近い図面を上位に返す用途に十分耐えうる結果が得られた。

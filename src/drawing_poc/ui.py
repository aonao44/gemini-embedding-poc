from __future__ import annotations

import base64
from pathlib import Path
import mimetypes

import streamlit as st

from drawing_poc.config import ensure_directories, load_settings
from drawing_poc.embedding import GeminiEmbeddingService
from drawing_poc.service import DrawingSearchService
from drawing_poc.vector_store import DrawingVectorStore


def create_service() -> DrawingSearchService:
    settings = load_settings()
    ensure_directories(settings)
    embedding_service = GeminiEmbeddingService(
        api_key=settings.gemini_api_key,
        embedding_model=settings.embedding_model,
    )
    vector_store = DrawingVectorStore(
        persist_dir=settings.chroma_dir,
        collection_name=settings.collection_name,
    )
    return DrawingSearchService(
        embedding_service=embedding_service,
        vector_store=vector_store,
        uploads_dir=settings.uploads_dir,
    )


def run_app() -> None:
    st.set_page_config(page_title="類似図面検索 PoC", layout="wide", initial_sidebar_state="collapsed")
    st.markdown(
        """
        <style>
        div.stButton > button[kind="primary"] {
            background-color: #0f9d58;
            border-color: #0f9d58;
            color: white;
        }
        div.stButton > button[kind="primary"]:hover {
            background-color: #0b8043;
            border-color: #0b8043;
            color: white;
        }
        .registered-card-title {
            font-size: 0.9rem;
            font-weight: 600;
            line-height: 1.35;
            min-height: 2.6em;
            margin: 0.6rem 0 0.25rem 0;
            overflow-wrap: anywhere;
        }
        .registered-card-meta {
            font-size: 0.76rem;
            color: #9aa0a6;
            line-height: 1.35;
            min-height: 2.4em;
            overflow-wrap: anywhere;
        }
        .registered-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 16px;
            align-items: stretch;
        }
        .registered-card {
            border: 1px solid rgba(250, 250, 250, 0.14);
            border-radius: 14px;
            background: rgba(255, 255, 255, 0.02);
            padding: 14px;
            height: 100%;
            display: flex;
            flex-direction: column;
        }
        .registered-card-image {
            height: 220px;
            border-radius: 10px;
            background: rgba(255, 255, 255, 0.03);
            overflow: hidden;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .registered-card-image img {
            width: 100%;
            height: 100%;
            object-fit: contain;
            display: block;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.title("類似図面検索 PoC")
    st.caption("Gemini Embedding 2 + ChromaDB + Streamlit")

    try:
        settings = load_settings()
        ensure_directories(settings)
        service = create_service()
    except Exception as exc:
        st.error(str(exc))
        return

    control_col1, control_col2 = st.columns([1.2, 2.8])
    with control_col1:
        top_k = st.radio("表示件数", options=[3, 5, 10], index=1, horizontal=True)
    with control_col2:
        st.caption(f"初期データ: {settings.seed_dir.name}")

    registration_tab, search_tab = st.tabs(["登録", "検索"])

    with registration_tab:
        render_registration_tab(service, settings.seed_dir)

    with search_tab:
        render_search_tab(service, top_k)


def render_registration_tab(service: DrawingSearchService, seed_dir: Path) -> None:
    st.subheader("図面登録")
    st.caption(f"現在の一括登録元フォルダ: {seed_dir}")
    seed_count = sum(1 for path in seed_dir.glob("*") if path.is_file())

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### サンプルデータをDBに反映")
        st.caption(f"現在のサンプル件数: {seed_count} 件")
        st.caption("既存の登録データを置き換えて、現在のサンプルフォルダ内容で検索DBを作り直します。")
        if st.button("サンプルデータをDBに反映", use_container_width=True):
            with st.spinner("登録中..."):
                results = service.rebuild_from_directory(seed_dir)
            added = sum(not item.skipped and item.method != "error" for item in results)
            errors = [item for item in results if item.method == "error"]
            st.success(f"反映完了: {added} 件を登録しました。")
            if errors:
                st.warning(f"無効ファイル {len(errors)} 件をスキップしました。")
                for item in errors:
                    st.caption(f"{item.filename}: {item.error}")
            st.rerun()

    with col2:
        st.markdown("#### 単体アップロード登録")
        uploaded = st.file_uploader(
            "PNG / JPEG / PDF を登録",
            type=["png", "jpg", "jpeg", "pdf"],
            key="register_file",
        )
        if uploaded is not None and st.button("この図面を登録", use_container_width=True):
            with st.spinner("登録中..."):
                result = service.register_uploaded_file(uploaded.name, uploaded.getvalue())
            if result.skipped:
                st.warning(f"{result.filename} は既に登録済みです。")
            else:
                st.success(f"{result.filename} を登録しました。埋め込み方式: {result.method}")

    st.markdown("#### データ管理")
    st.caption("DB を空にしたい場合だけ使ってください。サンプル更新時は上の「サンプルデータをDBに反映」で十分です。")
    if st.button("登録データを全削除", use_container_width=True):
        service.reset_all_data()
        st.success("登録データとアップロード保存ファイルを削除しました。")
        st.rerun()

    registered = service.list_registered_items()
    st.markdown("#### 登録済み図面一覧")
    if not registered:
        st.info("まだ図面が登録されていません。")
        return

    st.markdown(render_registered_grid(registered), unsafe_allow_html=True)


def render_search_tab(service: DrawingSearchService, top_k: int) -> None:
    st.subheader("類似検索")
    mode = st.radio(
        "参照図面の指定方法",
        options=["画像をアップロードして検索", "登録済み図面を選んで検索"],
        horizontal=True,
    )
    st.caption("スコアはベクトル空間での近さです。完全一致率ではなく、順位確認の目安として見てください。")

    reference_info: dict[str, str] | None = None
    reference_preview: str | None = None
    matches: list[dict[str, str | float]] = []

    if mode == "画像をアップロードして検索":
        uploaded = st.file_uploader(
            "参照図面をアップロード",
            type=["png", "jpg", "jpeg", "pdf"],
            key="search_file",
        )
        if uploaded is not None and st.button("類似検索を実行", type="primary", use_container_width=True):
            with st.spinner("検索中..."):
                stored, matches = service.search_by_uploaded_file(uploaded.name, uploaded.getvalue(), top_k)
            reference_info = {
                "filename": stored.original_name,
                "product_name": "アップロード図面",
                "thickness": "",
                "mime_type": stored.mime_type,
            }
            reference_preview = str(stored.preview_path or stored.saved_path)
    else:
        items = service.list_registered_items()
        if not items:
            st.info("登録済み図面がありません。先に登録タブから図面を追加してください。")
            return
        options = {f"{item['filename']} | {item.get('product_name', '')}": item["id"] for item in items}
        selected_label = st.selectbox("参照図面を選択", options=list(options.keys()))
        if st.button("選択図面で検索", type="primary", use_container_width=True):
            with st.spinner("検索中..."):
                reference_info, matches = service.search_by_registered_id(options[selected_label], top_k)
            reference_preview = reference_info["preview_path"]

    if not matches or reference_info is None or reference_preview is None:
        st.info("参照図面を指定して検索を実行すると、ここに比較結果が表示されます。")
        return

    if "selected_candidate_id" not in st.session_state:
        st.session_state.selected_candidate_id = str(matches[0]["id"])
    elif st.session_state.selected_candidate_id not in {str(match["id"]) for match in matches}:
        st.session_state.selected_candidate_id = str(matches[0]["id"])

    render_comparison(reference_info, reference_preview, matches)


def render_comparison(
    reference_info: dict[str, str],
    reference_preview: str,
    matches: list[dict[str, str | float]],
) -> None:
    st.markdown("### 参照図面と類似候補の比較")
    left_col, right_col = st.columns([1.2, 1.8], gap="large")

    with left_col:
        with st.container(border=True):
            st.markdown("#### 参照図面")
            st.image(reference_preview, use_container_width=True)
            st.write(reference_info["filename"])
            st.caption(
                f"{reference_info.get('product_name', '')} / "
                f"{reference_info.get('thickness', '-') or '-'} / "
                f"{reference_info.get('mime_type', '')}"
            )

    with right_col:
        st.markdown("#### 類似候補")
        for index, match in enumerate(matches, start=1):
            with st.container(border=True):
                cols = st.columns([1, 2.4, 1.2, 1])
                with cols[0]:
                    preview_path = Path(str(match["preview_path"]))
                    if preview_path.exists():
                        st.image(str(preview_path), use_container_width=True)
                with cols[1]:
                    st.write(f"{index}. {match['filename']}")
                    st.caption(
                        f"{match.get('product_name', '')} / "
                        f"{match.get('thickness', '-') or '-'}"
                    )
                with cols[2]:
                    similarity = float(match["similarity"])
                    st.metric("スコア", f"{similarity * 100:.1f}%")
                with cols[3]:
                    if st.button("比較する", key=f"compare_{match['id']}", use_container_width=True):
                        st.session_state.selected_candidate_id = str(match["id"])

    selected = next(
        (match for match in matches if str(match["id"]) == st.session_state.selected_candidate_id),
        matches[0],
    )
    st.markdown("### 拡大比較")
    compare_cols = st.columns(2, gap="large")
    with compare_cols[0]:
        st.markdown("#### 参照図面")
        st.image(reference_preview, use_container_width=True)
    with compare_cols[1]:
        st.markdown(f"#### 候補図面: {selected['filename']}")
        st.image(str(selected["preview_path"]), use_container_width=True)
        st.caption(
            f"スコア {float(selected['similarity']) * 100:.1f}% / "
            f"{selected.get('product_name', '')} / "
            f"{selected.get('thickness', '-') or '-'}"
        )


def render_registered_grid(items: list[dict[str, str]]) -> str:
    cards: list[str] = []
    for item in items:
        image_html = ""
        preview_path = Path(item["preview_path"])
        image_data_uri = file_to_data_uri(preview_path)
        if image_data_uri:
            image_html = (
                "<div class='registered-card-image'>"
                f"<img src='{image_data_uri}' alt='{escape_html(item['filename'])}'>"
                "</div>"
            )

        cards.append(
            (
                "<div class='registered-card'>"
                f"{image_html}"
                f"<div class='registered-card-title'>{escape_html(item['filename'])}</div>"
                "<div class='registered-card-meta'>"
                f"{escape_html(item.get('product_name', ''))}<br>"
                f"板厚: {escape_html(item.get('thickness', '-') or '-')}"
                "</div>"
                "</div>"
            )
        )

    return "<div class='registered-grid'>" + "".join(cards) + "</div>"


def file_to_data_uri(path: Path) -> str:
    if not path.exists():
        return ""
    mime_type, _ = mimetypes.guess_type(str(path))
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime_type or 'image/png'};base64,{encoded}"


def escape_html(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#x27;")
    )

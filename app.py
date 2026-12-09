"""Streamlit dashboard for The Lost & Found Detective."""

from __future__ import annotations

import datetime as dt
import html
import math
from typing import Any

import streamlit as st

from agents import DetectiveMatchResult, find_matches, get_api_key_status
from db import DEFAULT_CATEGORIES, add_item, filter_items, load_items

st.set_page_config(
    page_title="The Lost & Found Detective",
    page_icon="🕵️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CUSTOM_CSS = """
<style>
/* Dark-mode detective investigation console base with layered atmospheric depth */
.stApp,
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(ellipse 65% 42% at 10% 0%, rgba(56, 189, 248, 0.12) 0%, transparent 62%),
        radial-gradient(ellipse 52% 36% at 92% 4%, rgba(245, 158, 11, 0.08) 0%, transparent 58%),
        radial-gradient(ellipse 58% 45% at 82% 96%, rgba(16, 185, 129, 0.06) 0%, transparent 60%),
        radial-gradient(ellipse 50% 40% at 14% 92%, rgba(14, 165, 233, 0.05) 0%, transparent 58%),
        linear-gradient(180deg, #070b14 0%, #0a101f 48%, #070c17 100%) !important;
    background-attachment: fixed !important;
    color: #f1f5f9 !important;
}

[data-testid="stHeader"] {
    background-color: rgba(9, 13, 22, 0.85) !important;
    backdrop-filter: blur(8px);
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}

/* Elevated console panels & item cards */
[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 14px !important;
    background: linear-gradient(180deg, rgba(17, 24, 39, 0.94), rgba(13, 19, 32, 0.94)) !important;
    border: 1px solid rgba(56, 189, 248, 0.16) !important;
    padding: 0.45rem 0.55rem 0.55rem 0.55rem !important;
    box-shadow: 0 4px 16px rgba(2, 6, 23, 0.4);
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: rgba(56, 189, 248, 0.36) !important;
    box-shadow: 0 6px 24px rgba(8, 145, 178, 0.11), 0 4px 12px rgba(2, 6, 23, 0.5);
}

/* Hero console header */
.detective-hero {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 1.35rem 1.6rem;
    border-radius: 16px;
    border: 1px solid rgba(56, 189, 248, 0.28);
    background:
        linear-gradient(135deg, rgba(15, 23, 42, 0.96), rgba(17, 24, 39, 0.94)),
        radial-gradient(circle at top right, rgba(56, 189, 248, 0.14), transparent 55%);
    box-shadow: 0 0 28px rgba(56, 189, 248, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.04);
    margin-bottom: 1.15rem;
}

.console-eyebrow {
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #38bdf8;
    margin-bottom: 0.35rem;
}

.detective-title {
    margin: 0;
    font-size: 1.8rem;
    font-weight: 750;
    letter-spacing: -0.02em;
    color: #f8fafc;
}

.detective-subtitle {
    margin: 0.3rem 0 0 0;
    font-size: 0.95rem;
    color: #cbd5e1;
}

/* Metric tiles */
[data-testid="stMetric"] {
    background: linear-gradient(180deg, rgba(17, 24, 39, 0.95), rgba(15, 23, 42, 0.95));
    border: 1px solid rgba(56, 189, 248, 0.18);
    border-radius: 12px;
    padding: 0.8rem 1rem;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.03);
}

[data-testid="stMetricLabel"] {
    color: #94a3b8 !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

[data-testid="stMetricValue"] {
    color: #f8fafc !important;
    font-weight: 750 !important;
}

/* Console navigation tabs */
[data-baseweb="tab-list"] {
    gap: 0.4rem;
    border-bottom: 1px solid rgba(148, 163, 184, 0.2) !important;
    padding-bottom: 0.2rem;
}

[data-baseweb="tab"] {
    border-radius: 10px 10px 0 0 !important;
    color: #94a3b8 !important;
    font-weight: 600 !important;
    padding: 0.55rem 1rem !important;
    background-color: transparent !important;
}

[data-baseweb="tab"]:hover {
    color: #e2e8f0 !important;
    background-color: rgba(56, 189, 248, 0.07) !important;
}

[data-baseweb="tab"][aria-selected="true"] {
    color: #38bdf8 !important;
    background-color: rgba(56, 189, 248, 0.1) !important;
    border-bottom: 2px solid #38bdf8 !important;
}

/* Inputs, textareas, selectboxes */
[data-baseweb="input"] > div,
[data-baseweb="textarea"] > div,
[data-baseweb="select"] > div {
    background-color: #0b1220 !important;
    border-color: rgba(148, 163, 184, 0.28) !important;
    color: #f1f5f9 !important;
    border-radius: 10px !important;
}

[data-baseweb="input"] > div:focus-within,
[data-baseweb="textarea"] > div:focus-within,
[data-baseweb="select"] > div:focus-within {
    border-color: #38bdf8 !important;
    box-shadow: 0 0 0 1px rgba(56, 189, 248, 0.35) !important;
}

input,
textarea {
    color: #f1f5f9 !important;
}

label,
.stRadio label,
.stSlider label {
    color: #cbd5e1 !important;
    font-weight: 500 !important;
}

/* Buttons */
.stButton > button,
.stFormSubmitButton > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.18s ease !important;
}

.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(135deg, #0284c7, #0ea5e9) !important;
    color: #f8fafc !important;
    border: 1px solid rgba(125, 211, 252, 0.45) !important;
    box-shadow: 0 0 18px rgba(14, 165, 233, 0.25) !important;
}

.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #0369a1, #0284c7) !important;
    box-shadow: 0 0 24px rgba(56, 189, 248, 0.38) !important;
}

.stButton > button[kind="secondary"] {
    background-color: rgba(19, 28, 46, 0.92) !important;
    color: #cbd5e1 !important;
    border: 1px solid rgba(56, 189, 248, 0.26) !important;
    padding: 0.38rem 0.9rem !important;
    font-size: 0.84rem !important;
    min-height: 2.2rem !important;
}

.stButton > button[kind="secondary"]:hover {
    background-color: rgba(25, 37, 60, 0.98) !important;
    border-color: rgba(56, 189, 248, 0.55) !important;
    color: #f8fafc !important;
    box-shadow: 0 0 12px rgba(56, 189, 248, 0.14) !important;
}

/* Expanders */
[data-testid="stExpander"] {
    background-color: rgba(11, 18, 32, 0.85) !important;
    border: 1px solid rgba(148, 163, 184, 0.22) !important;
    border-radius: 10px !important;
}

/* Status, engine mode & confidence pills */
.pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.24rem 0.7rem;
    border-radius: 999px;
    font-size: 0.73rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    line-height: 1.3;
    white-space: nowrap;
}

.pill-lost {
    background-color: rgba(245, 158, 11, 0.16);
    color: #fcd34d;
    border: 1px solid rgba(251, 191, 36, 0.45);
}

.pill-found {
    background-color: rgba(20, 184, 166, 0.16);
    color: #5eead4;
    border: 1px solid rgba(45, 212, 191, 0.45);
}

.pill-rank {
    background-color: rgba(56, 189, 248, 0.15);
    color: #7dd3fc;
    border: 1px solid rgba(56, 189, 248, 0.4);
}

.pill-high {
    background-color: rgba(16, 185, 129, 0.18);
    color: #6ee7b7;
    border: 1px solid rgba(52, 211, 153, 0.48);
    box-shadow: 0 0 12px rgba(16, 185, 129, 0.15);
}

.pill-medium {
    background-color: rgba(245, 158, 11, 0.18);
    color: #fcd34d;
    border: 1px solid rgba(251, 191, 36, 0.48);
    box-shadow: 0 0 12px rgba(245, 158, 11, 0.12);
}

.pill-low {
    background-color: rgba(148, 163, 184, 0.16);
    color: #cbd5e1;
    border: 1px solid rgba(148, 163, 184, 0.35);
}

.pill-id {
    background-color: rgba(15, 23, 42, 0.9);
    color: #cbd5e1;
    border: 1px solid rgba(148, 163, 184, 0.35);
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}

.pill-api-ok {
    background-color: rgba(16, 185, 129, 0.16);
    color: #6ee7b7;
    border: 1px solid rgba(52, 211, 153, 0.48);
    box-shadow: 0 0 16px rgba(16, 185, 129, 0.18);
}

.pill-api-off {
    background-color: rgba(245, 158, 11, 0.16);
    color: #fcd34d;
    border: 1px solid rgba(251, 191, 36, 0.48);
    box-shadow: 0 0 16px rgba(245, 158, 11, 0.14);
}

.pill-mode-ai {
    background-color: rgba(56, 189, 248, 0.16);
    color: #7dd3fc;
    border: 1px solid rgba(56, 189, 248, 0.48);
    box-shadow: 0 0 14px rgba(56, 189, 248, 0.16);
}

.pill-mode-fallback {
    background-color: rgba(245, 158, 11, 0.16);
    color: #fcd34d;
    border: 1px solid rgba(251, 191, 36, 0.48);
    box-shadow: 0 0 14px rgba(245, 158, 11, 0.14);
}

.pill-mode-empty {
    background-color: rgba(148, 163, 184, 0.15);
    color: #cbd5e1;
    border: 1px solid rgba(148, 163, 184, 0.35);
}

/* Confidence meter bar */
.conf-bar-track {
    width: 100%;
    height: 7px;
    border-radius: 999px;
    background-color: rgba(148, 163, 184, 0.18);
    overflow: hidden;
    margin-top: 0.35rem;
}

.conf-bar-fill-high {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #10b981, #34d399);
    box-shadow: 0 0 10px rgba(52, 211, 153, 0.45);
}

.conf-bar-fill-medium {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #d97706, #fbbf24);
    box-shadow: 0 0 10px rgba(251, 191, 36, 0.4);
}

.conf-bar-fill-low {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #64748b, #94a3b8);
}

.card-header-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    flex-wrap: wrap;
    margin-bottom: 0.6rem;
}

.card-title {
    margin: 0.05rem 0 0.45rem 0;
    font-size: 1.06rem;
    font-weight: 650;
    line-height: 1.36;
    color: #f8fafc;
}

.card-title-clamp {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    min-height: 2.72em;
}

.meta-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem 1rem;
    font-size: 0.83rem;
    color: #94a3b8;
    margin-bottom: 0.65rem;
}

.meta-row-compact {
    min-height: 2.65em;
    align-content: flex-start;
}

.card-desc {
    font-size: 0.91rem;
    line-height: 1.55;
    color: #e2e8f0;
    margin-bottom: 0.65rem;
}

.card-desc-clamp {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    min-height: 2.85em;
    margin-bottom: 0.55rem;
}

.page-pill {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 0.32rem 0.78rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    color: #cbd5e1;
    background-color: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(56, 189, 248, 0.25);
    white-space: nowrap;
}

.contact-hint-row {
    font-size: 0.83rem;
    line-height: 1.48;
    color: #94a3b8;
    padding: 0.5rem 0 0.1rem 0.7rem;
    margin: 0.55rem 0 0.65rem 0;
    border-top: 1px solid rgba(148, 163, 184, 0.14);
    border-left: 2px solid rgba(56, 189, 248, 0.42);
}

.contact-hint-row strong {
    color: #cbd5e1;
    font-weight: 600;
}

.clue-chip {
    display: inline-block;
    font-size: 0.79rem;
    font-weight: 500;
    color: #bae6fd;
    padding: 0.24rem 0.62rem;
    margin: 0.2rem 0.35rem 0.2rem 0;
    border-radius: 8px;
    background-color: rgba(56, 189, 248, 0.11);
    border: 1px solid rgba(56, 189, 248, 0.28);
}

.engine-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.65rem;
    margin-bottom: 0.55rem;
}

.engine-caption {
    font-size: 0.82rem;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-weight: 700;
}

.guidance-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 0.65rem;
    margin-top: 0.55rem;
}

.guidance-cell {
    padding: 0.55rem 0.75rem;
    border-radius: 10px;
    background-color: rgba(15, 23, 42, 0.92);
    border: 1px solid rgba(148, 163, 184, 0.22);
    font-size: 0.84rem;
    color: #e2e8f0;
}

.guidance-label {
    display: block;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #38bdf8;
    margin-bottom: 0.2rem;
}

.empty-state {
    text-align: center;
    padding: 2rem 1rem;
    color: #cbd5e1;
}
</style>
"""


def pluralize(count: int, singular: str, plural: str | None = None) -> str:
    word = singular if count == 1 else (plural or f"{singular}s")
    return f"{count} {word}"


def clean_signal_label(text: str) -> str:
    cleaned = " ".join(text.strip().split()).rstrip(".")
    if not cleaned:
        return ""
    if cleaned[0].islower():
        return cleaned[0].upper() + cleaned[1:]
    return cleaned


def status_pill_html(status: str) -> str:
    norm = status.strip().lower()
    if norm == "found":
        return '<span class="pill pill-found">FOUND</span>'
    return '<span class="pill pill-lost">LOST</span>'


def confidence_pill_html(score: int, label: str) -> str:
    tier = label.strip().lower()
    css_class = {
        "high": "pill-high",
        "medium": "pill-medium",
        "low": "pill-low",
    }.get(tier, "pill-low")
    return f'<span class="pill {css_class}">{score}% &middot; {html.escape(label)} Confidence</span>'


def confidence_meter_html(score: int, label: str) -> str:
    clamped = max(0, min(100, int(score)))
    tier = label.strip().lower()
    fill_class = {
        "high": "conf-bar-fill-high",
        "medium": "conf-bar-fill-medium",
        "low": "conf-bar-fill-low",
    }.get(tier, "conf-bar-fill-low")
    return (
        '<div class="conf-bar-track">'
        f'<div class="{fill_class}" style="width: {clamped}%;"></div>'
        "</div>"
    )


def engine_mode_pill_html(result: DetectiveMatchResult) -> str:
    if not result.candidate_items:
        return f'<span class="pill pill-mode-empty">● {html.escape(result.mode_label)}</span>'
    if result.used_fallback:
        return f'<span class="pill pill-mode-fallback">● {html.escape(result.mode_label)}</span>'
    model_tag = html.escape(result.model_name)
    return f'<span class="pill pill-mode-ai">● {html.escape(result.mode_label)} &middot; {model_tag}</span>'


def render_item_card(
    item: dict[str, Any],
    *,
    show_ai_button: bool = True,
    key_prefix: str = "browse",
    defer_select_rerun: bool = False,
    compact_browse: bool = False,
) -> None:
    item_id = html.escape(str(item.get("id", "N/A")))
    name = html.escape(str(item.get("item_name", "Unnamed Item")))
    category = html.escape(str(item.get("category", "Other")))
    location = html.escape(str(item.get("location", "Unknown")))
    date_str = html.escape(str(item.get("date", "Unknown")))
    desc = html.escape(str(item.get("description", "")))
    contact = html.escape(str(item.get("contact_hint", "")))

    title_cls = "card-title card-title-clamp" if compact_browse else "card-title"
    meta_cls = "meta-row meta-row-compact" if compact_browse else "meta-row"
    desc_cls = "card-desc card-desc-clamp" if compact_browse else "card-desc"

    with st.container(border=True):
        body_html = f"""
            <div class="card-header-row">
                {status_pill_html(str(item.get("status", "lost")))}
                <span class="pill pill-id">{item_id}</span>
            </div>
            <div class="{title_cls}" title="{name}">{name}</div>
            <div class="{meta_cls}">
                <span>📁 {category}</span>
                <span>📍 {location}</span>
                <span>📅 {date_str}</span>
            </div>
            <div class="{desc_cls}">{desc}</div>
        """
        if not compact_browse:
            body_html += f'<div class="contact-hint-row"><strong>Contact hint:</strong> {contact}</div>'

        st.markdown(body_html, unsafe_allow_html=True)

        if compact_browse:
            with st.expander("Contact & full notes", expanded=False):
                st.markdown(f"**Full description:** {desc}")
                st.markdown(
                    f'<div class="contact-hint-row"><strong>Contact hint:</strong> {contact}</div>',
                    unsafe_allow_html=True,
                )

        if show_ai_button:
            if st.button(
                "🕵️ Queue in AI Detective",
                key=f"{key_prefix}_inspect_{item.get('id')}",
                use_container_width=False,
            ):
                notice = f"Loaded {item.get('id')} ({item.get('item_name')}) into the AI Detective Match tab."
                st.session_state["queued_notice"] = notice
                if defer_select_rerun:
                    st.session_state["pending_select_id"] = item.get("id")
                    st.rerun()
                else:
                    st.session_state["selected_item_id"] = item.get("id")
                    st.session_state["detective_item_select"] = item.get("id")
                    st.session_state["match_input_mode"] = "Pick an existing report"
                    st.toast(
                        f"Queued {item.get('id')} — open the 'AI Detective Match' tab to investigate.",
                        icon="🕵️",
                    )


def render_header(items: list[dict[str, Any]], key_ok: bool, key_msg: str) -> None:
    api_badge = (
        '<span class="pill pill-api-ok">● Live Gemini AI Ready</span>'
        if key_ok
        else '<span class="pill pill-api-off">● Offline Heuristic Mode</span>'
    )

    st.markdown(
        f"""
        <div class="detective-hero">
            <div>
                <div class="console-eyebrow">Investigation Console &middot; Case Database &amp; Cross-Reference Engine</div>
                <h1 class="detective-title">🕵️ The Lost &amp; Found Detective</h1>
                <p class="detective-subtitle">
                    Cross-reference lost &amp; found reports with Live Gemini AI reasoning, confidence scoring, and ownership verification clues.
                </p>
            </div>
            <div>{api_badge}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not key_ok:
        st.warning(
            f"**Gemini API Key Notice:** {key_msg} "
            "You can still browse items, submit reports, and run the **Offline Heuristic Fallback** matcher.",
            icon="🔑",
        )

    lost_count = sum(1 for row in items if row.get("status") == "lost")
    found_count = sum(1 for row in items if row.get("status") == "found")
    category_count = len({row.get("category", "Other") for row in items})

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Reports", len(items))
    m2.metric("Lost Reports", lost_count)
    m3.metric("Found Reports", found_count)
    m4.metric("Categories", category_count)


BROWSE_PAGE_SIZE = 6


def _set_browse_page(target_page: int) -> None:
    st.session_state["browse_page"] = max(1, target_page)


def render_browse_tab(items: list[dict[str, Any]]) -> None:
    if st.session_state.get("queued_notice"):
        st.info(st.session_state["queued_notice"], icon="🕵️")

    categories = ["All"] + sorted({row.get("category", "Other") for row in items})
    locations = ["All"] + sorted({row.get("location", "") for row in items if row.get("location")})

    with st.container(border=True):
        search_col, reset_col = st.columns([5.6, 1.0], gap="medium", vertical_alignment="bottom")
        with search_col:
            query = st.text_input(
                "Search keywords",
                placeholder="Search brand, color, sticker, ID, or location...",
                key="browse_query",
            )

        f1, f2, f3, f4 = st.columns([0.95, 1.25, 1.75, 1.15], gap="medium")
        status_filter = f1.selectbox("Status", ["All", "Lost", "Found"], key="browse_status")
        cat_filter = f2.selectbox("Category", categories, key="browse_category")
        loc_filter = f3.selectbox("Location", locations, key="browse_location")
        sort_order = f4.selectbox("Sort by", ["Newest first", "Oldest first"], key="browse_sort")

        filters_active = any(
            [
                bool(query.strip()),
                status_filter != "All",
                cat_filter != "All",
                loc_filter != "All",
                sort_order != "Newest first",
            ]
        )
        if filters_active:
            with reset_col:
                if st.button("↺ Reset", key="reset_browse_top", use_container_width=True):
                    st.session_state["pending_reset_filters"] = True
                    st.rerun()

    filter_sig = (query.strip(), status_filter, cat_filter, loc_filter, sort_order)
    if st.session_state.get("last_browse_filter_sig") != filter_sig:
        st.session_state["last_browse_filter_sig"] = filter_sig
        st.session_state["browse_page"] = 1

    filtered = filter_items(
        items,
        query=query,
        status=status_filter,
        category=cat_filter,
        location=loc_filter,
        newest_first=(sort_order == "Newest first"),
    )

    if not filtered:
        st.caption(f"Showing **0** of **{pluralize(len(items), 'report')}**")
        with st.container(border=True):
            st.markdown(
                """
                <div class="empty-state">
                    <h3>No matching reports found</h3>
                    <p>Try broadening your keyword search or clearing the category/location filters.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            col_a, col_b, col_c = st.columns([1, 1, 1])
            with col_b:
                if st.button("Reset Filters", use_container_width=True, key="reset_browse_filters"):
                    st.session_state["pending_reset_filters"] = True
                    st.rerun()
        return

    total_filtered = len(filtered)
    total_pages = max(1, math.ceil(total_filtered / BROWSE_PAGE_SIZE))
    current_page = min(max(1, int(st.session_state.get("browse_page", 1))), total_pages)
    st.session_state["browse_page"] = current_page
    show_all = bool(st.session_state.get("browse_show_all", False))

    if show_all:
        visible_items = filtered
        range_label = (
            f"Showing all **{total_filtered}** matching "
            f"{('report' if total_filtered == 1 else 'reports')} (of {len(items)} total)"
        )
    else:
        start_idx = (current_page - 1) * BROWSE_PAGE_SIZE
        end_idx = min(start_idx + BROWSE_PAGE_SIZE, total_filtered)
        visible_items = filtered[start_idx:end_idx]
        range_label = (
            f"Showing **{start_idx + 1}–{end_idx}** of **{total_filtered}** matching "
            f"{('report' if total_filtered == 1 else 'reports')} (Page **{current_page}** of **{total_pages}**)"
        )

    if not show_all and total_pages > 1:
        ctrl_info, ctrl_toggle, ctrl_prev, ctrl_page, ctrl_next = st.columns(
            [3.25, 1.15, 0.85, 1.05, 0.85],
            gap="small",
            vertical_alignment="center",
        )
        with ctrl_info:
            st.caption(range_label)
        with ctrl_toggle:
            st.toggle("Show all", key="browse_show_all")
        with ctrl_prev:
            st.button(
                "◀ Prev",
                key="browse_prev_top",
                disabled=(current_page <= 1),
                use_container_width=True,
                on_click=_set_browse_page,
                args=(current_page - 1,),
            )
        with ctrl_page:
            st.markdown(
                f'<div style="text-align:center;"><span class="page-pill">Page {current_page} / {total_pages}</span></div>',
                unsafe_allow_html=True,
            )
        with ctrl_next:
            st.button(
                "Next ▶",
                key="browse_next_top",
                disabled=(current_page >= total_pages),
                use_container_width=True,
                on_click=_set_browse_page,
                args=(current_page + 1,),
            )
    else:
        ctrl_info, ctrl_toggle = st.columns(
            [4.9, 1.1],
            gap="small",
            vertical_alignment="center",
        )
        with ctrl_info:
            st.caption(range_label)
        with ctrl_toggle:
            st.toggle("Show all", key="browse_show_all")

    for idx in range(0, len(visible_items), 2):
        cols = st.columns(2, gap="large")
        for col_idx in range(2):
            if idx + col_idx < len(visible_items):
                with cols[col_idx]:
                    render_item_card(
                        visible_items[idx + col_idx],
                        show_ai_button=True,
                        key_prefix="browse",
                        compact_browse=True,
                    )

    if not show_all and total_pages > 1:
        sp_left, b_prev, b_page, b_next, sp_right = st.columns(
            [2.0, 0.9, 1.1, 0.9, 2.0],
            gap="small",
            vertical_alignment="center",
        )
        with b_prev:
            st.button(
                "◀ Previous",
                key="browse_prev_bottom",
                disabled=(current_page <= 1),
                use_container_width=True,
                on_click=_set_browse_page,
                args=(current_page - 1,),
            )
        with b_page:
            st.markdown(
                f'<div style="text-align:center;"><span class="page-pill">Page {current_page} of {total_pages}</span></div>',
                unsafe_allow_html=True,
            )
        with b_next:
            st.button(
                "Next ▶",
                key="browse_next_bottom",
                disabled=(current_page >= total_pages),
                use_container_width=True,
                on_click=_set_browse_page,
                args=(current_page + 1,),
            )


def render_match_results(result: DetectiveMatchResult) -> None:
    report = result.report

    if result.notice_level == "error":
        st.error(result.notice_message, icon="🚨")
    elif result.notice_level == "warning":
        st.warning(result.notice_message, icon="⚠️")
    elif result.notice_level == "info":
        st.info(result.notice_message, icon="ℹ️")
    else:
        st.success(result.notice_message, icon="✅")

    with st.container(border=True):
        st.markdown(
            f"""
            <div class="engine-row">
                <span class="engine-caption">Investigation Engine Result</span>
                {engine_mode_pill_html(result)}
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write(report.summary)

    if not report.matches:
        with st.container(border=True):
            st.markdown(
                """
                <div class="empty-state">
                    <h3>No candidate matches surfaced</h3>
                    <p>Add more distinguishing details or check back as new lost/found reports arrive.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        for rank, match in enumerate(report.matches, start=1):
            matched_item = result.candidate_items.get(match.item_id)
            if not matched_item:
                continue

            item_name = html.escape(str(matched_item.get("item_name", "Unnamed Item")))
            item_id = html.escape(str(matched_item.get("id", "")))
            category = html.escape(str(matched_item.get("category", "Other")))
            location = html.escape(str(matched_item.get("location", "")))
            date_str = html.escape(str(matched_item.get("date", "")))
            desc = html.escape(str(matched_item.get("description", "")))
            contact = html.escape(str(matched_item.get("contact_hint", "")))

            with st.container(border=True):
                top_left, top_right = st.columns([2.8, 1.4])
                with top_left:
                    st.markdown(
                        f"""
                        <div class="card-header-row">
                            <span>
                                <span class="pill pill-rank">Match #{rank}</span>
                                &nbsp; {status_pill_html(str(matched_item.get("status", "found")))}
                                &nbsp; <span class="pill pill-id">{item_id}</span>
                            </span>
                        </div>
                        <div class="card-title">{item_name}</div>
                        """,
                        unsafe_allow_html=True,
                    )
                with top_right:
                    st.markdown(
                        f"<div style='text-align:right; margin-bottom:0.25rem;'>{confidence_pill_html(match.confidence, match.confidence_label)}</div>"
                        f"{confidence_meter_html(match.confidence, match.confidence_label)}",
                        unsafe_allow_html=True,
                    )

                st.markdown(
                    f"""
                    <div class="meta-row">
                        <span>📁 {category}</span>
                        <span>📍 {location}</span>
                        <span>📅 {date_str}</span>
                    </div>
                    <div class="card-desc">{desc}</div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown(f"**Detective Reasoning:** {match.reasoning}")

                cleaned_clues = [c for c in (clean_signal_label(raw) for raw in match.detective_clues) if c]
                if cleaned_clues:
                    clues_html = "".join(
                        f'<span class="clue-chip">🔍 {html.escape(clue)}</span>'
                        for clue in cleaned_clues
                    )
                    st.markdown(f"<div>{clues_html}</div>", unsafe_allow_html=True)

                with st.expander(f"Verification Questions & Next Steps ({matched_item.get('id', '')})", expanded=(rank == 1)):
                    if match.verification_questions:
                        st.markdown("**Suggested ownership verification questions:**")
                        for q in match.verification_questions:
                            st.markdown(f"- {q}")
                    st.markdown(f"**Next steps ({matched_item.get('id', '')}):** {match.next_steps}")
                    st.markdown(
                        f"""
                        <div class="guidance-grid">
                            <div class="guidance-cell">
                                <span class="guidance-label">Matched Record Location ({item_id})</span>
                                📍 {location}
                            </div>
                            <div class="guidance-cell">
                                <span class="guidance-label">Item-Specific Contact / Pickup Hint</span>
                                📞 {contact}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    if report.general_tips:
        with st.expander("Detective Recovery & Verification Tips"):
            for tip in report.general_tips:
                st.markdown(f"- {tip}")


def render_detective_tab(items: list[dict[str, Any]]) -> None:
    if not items:
        st.info("Add at least one item in 'Report Lost / Found Item' to run AI matching.")
        return

    mode = st.radio(
        "Investigation input source",
        ["Pick an existing report", "Describe an item manually"],
        horizontal=True,
        key="match_input_mode",
    )

    target_item: dict[str, Any] | None = None
    left_col, right_col = st.columns([1.15, 1], gap="large")

    with left_col:
        if mode == "Pick an existing report":
            option_ids = [item["id"] for item in items]
            item_by_id = {item["id"]: item for item in items}

            default_id = st.session_state.get("selected_item_id")
            if st.session_state.get("detective_item_select") not in option_ids:
                st.session_state["detective_item_select"] = (
                    default_id if default_id in option_ids else option_ids[0]
                )

            chosen_id = st.selectbox(
                "Select a lost or found report to investigate",
                options=option_ids,
                format_func=lambda iid: (
                    f"[{item_by_id[iid]['status'].upper()}] {iid} — {item_by_id[iid]['item_name']} ({item_by_id[iid]['location']})"
                ),
                key="detective_item_select",
            )
            st.session_state["selected_item_id"] = chosen_id
            target_item = item_by_id[chosen_id]
        else:
            with st.container(border=True):
                st.subheader("Custom Investigation Query")
                q_status = st.selectbox("Item status", ["lost", "found"], format_func=str.upper, key="custom_status")
                q_name = st.text_input("Item name", placeholder="e.g., Black Sony headphones", key="custom_name")
                q_cat = st.selectbox("Category", DEFAULT_CATEGORIES, key="custom_cat")
                q_loc = st.text_input("Location", placeholder="e.g., Central Library", key="custom_loc")
                q_date = st.date_input("Date", value=dt.date.today(), key="custom_date")
                q_desc = st.text_area(
                    "Description & clues",
                    placeholder="Color, brand, stickers, scratches, case details...",
                    height=110,
                    key="custom_desc",
                )
                target_item = {
                    "id": "CUSTOM-QUERY",
                    "status": q_status,
                    "item_name": q_name.strip(),
                    "category": q_cat,
                    "location": q_loc.strip(),
                    "date": q_date.isoformat(),
                    "description": q_desc.strip(),
                    "contact_hint": "Provided directly by current user",
                }

        max_results = st.slider("Max ranked candidates", min_value=1, max_value=8, value=4, key="detective_max_results")
        run_clicked = st.button("🔎 Run AI Detective Match", type="primary", use_container_width=True)

    with right_col:
        st.markdown("**Target Report Preview**")
        if target_item and (target_item.get("item_name") or target_item.get("description")):
            render_item_card(target_item, show_ai_button=False, key_prefix="preview")
        else:
            with st.container(border=True):
                st.caption("Enter an item name and description on the left to preview your investigation target.")

    if run_clicked and target_item is not None:
        if mode == "Describe an item manually" and (
            not target_item["item_name"] or not target_item["description"]
        ):
            st.error("Please enter at least an item name and description before running the detective match.")
            return

        st.session_state.pop("queued_notice", None)
        with st.spinner("Inspecting clues, comparing locations, and ranking matches..."):
            result = find_matches(target_item, items, max_results=max_results)
        st.session_state["last_match_result"] = result
        st.session_state["last_match_target_id"] = target_item.get("id")

    last_result: DetectiveMatchResult | None = st.session_state.get("last_match_result")
    if last_result is not None and target_item is not None:
        if st.session_state.get("last_match_target_id") == target_item.get("id"):
            st.divider()
            st.subheader("Detective Case Findings")
            render_match_results(last_result)


def render_report_tab() -> None:
    st.markdown(
        "Submit a new lost or found report below. Entries are saved immediately to `items_db.json` "
        "and become searchable across the dashboard and AI Detective."
    )

    with st.form("report_item_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        status = c1.selectbox("Report Type *", ["lost", "found"], format_func=lambda s: s.upper())
        category_choice = c2.selectbox("Category *", DEFAULT_CATEGORIES)

        c3, c4 = st.columns([1.4, 1])
        item_name = c3.text_input("Item Name *", placeholder="e.g., Silver MacBook Air Charger or Blue Backpack")
        report_date = c4.date_input("Date Lost / Found *", value=dt.date.today())

        location = st.text_input(
            "Location *",
            placeholder="e.g., Central Library — 2nd Floor Reading Room",
        )
        description = st.text_area(
            "Detailed Description *",
            placeholder="Include brand, color, size, stickers, scratches, contents, or other identifying clues...",
            height=120,
        )
        contact_hint = st.text_input(
            "Contact Hint *",
            placeholder="e.g., Campus Security Desk Ext. 310 or first name + non-sensitive contact note",
        )

        submitted = st.form_submit_button("💾 Submit Report to Database", type="primary", use_container_width=True)

    if submitted:
        try:
            created = add_item(
                status=status,
                item_name=item_name,
                category=category_choice,
                location=location,
                date=report_date.isoformat(),
                description=description,
                contact_hint=contact_hint,
            )
        except ValueError as exc:
            st.error(str(exc), icon="⚠️")
            return
        except Exception as exc:
            st.error(f"Could not save report to items_db.json: {exc}", icon="🚨")
            return

        st.session_state["pending_select_id"] = created["id"]
        st.session_state["last_created_item"] = created
        st.rerun()

    if st.session_state.get("last_created_item"):
        created = st.session_state.pop("last_created_item")
        st.success(
            f"Saved **{created['id']}** ({created['status'].upper()}: {created['item_name']}) to `items_db.json`!",
            icon="✅",
        )
        render_item_card(created, show_ai_button=True, key_prefix="created", defer_select_rerun=True)


def main() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    if st.session_state.pop("pending_reset_filters", False):
        st.session_state["browse_query"] = ""
        st.session_state["browse_status"] = "All"
        st.session_state["browse_category"] = "All"
        st.session_state["browse_location"] = "All"
        st.session_state["browse_sort"] = "Newest first"
        st.session_state["browse_page"] = 1
        st.session_state["browse_show_all"] = False

    if "pending_select_id" in st.session_state:
        pending_id = st.session_state.pop("pending_select_id")
        st.session_state["selected_item_id"] = pending_id
        st.session_state["detective_item_select"] = pending_id
        st.session_state["match_input_mode"] = "Pick an existing report"

    try:
        items = load_items()
    except Exception as exc:
        st.error(f"Failed to load items_db.json: {exc}")
        st.stop()

    key_ok, key_msg = get_api_key_status()
    render_header(items, key_ok, key_msg)

    tab_browse, tab_detective, tab_report = st.tabs(
        [
            "🔎 Browse & Filter Items",
            "🕵️ AI Detective Match",
            "📝 Report Lost / Found Item",
        ]
    )

    with tab_browse:
        render_browse_tab(items)

    with tab_detective:
        render_detective_tab(items)

    with tab_report:
        render_report_tab()


if __name__ == "__main__":
    main()

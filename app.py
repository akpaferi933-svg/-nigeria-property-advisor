import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from backend import (
    PROPERTY_TYPE_MULTIPLIERS,
    init_db,
    get_states,
    get_areas_for_state,
    get_location_metrics,
    get_top_growth_locations,
    save_analysis,
    fetch_saved_analyses,
    delete_saved_analysis,
    upsert_market_override,
)
from model_engine import (
    get_historical_trend,
    forecast_property_values,
    build_all_locations_map_df,
    train_valuation_model,
)

st.set_page_config(
    page_title="Nigeria Property Valuation & Forecast Advisor",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()


def fmt_naira(val) -> str:
    if val is None or pd.isna(val):
        return "—"
    return f"₦{int(round(val)):,}"


# Session state defaults
if "active_page" not in st.session_state:
    st.session_state.active_page = "Dashboard"
if "sel_state" not in st.session_state:
    st.session_state.sel_state = "FCT Abuja"
if "sel_area" not in st.session_state:
    st.session_state.sel_area = "Asokoro"
if "sel_prop" not in st.session_state:
    st.session_state.sel_prop = "Detached House"
if "admin_unlocked" not in st.session_state:
    st.session_state.admin_unlocked = False
if "view_record" not in st.session_state:
    st.session_state.view_record = None
if "saved_page_num" not in st.session_state:
    st.session_state.saved_page_num = 1

# Visual Theme CSS matching the UI/UX design specifications
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Main light cool-gray canvas */
    .stApp {
        background-color: #F3F6FA;
        color: #0F172A;
    }

    /* Hide default Streamlit chrome */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header[data-testid="stHeader"] {
        background: transparent;
    }

    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 2.5rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
        max-width: 1440px;
    }

    /* Deep Navy Sidebar (#0B2239) */
    section[data-testid="stSidebar"] {
        background-color: #0B2239 !important;
        border-right: 1px solid #132F4C;
        width: 255px !important;
    }
    section[data-testid="stSidebar"] > div {
        background-color: #0B2239 !important;
        padding-top: 1.25rem;
    }

    /* Sidebar Navigation Buttons */
    section[data-testid="stSidebar"] .stButton > button {
        width: 100%;
        text-align: left !important;
        justify-content: flex-start !important;
        background: transparent !important;
        color: #CBD5E1 !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.72rem 1rem !important;
        font-size: 0.94rem !important;
        font-weight: 500 !important;
        margin-bottom: 0.25rem !important;
        transition: all 0.15s ease;
    }
    section[data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(255, 255, 255, 0.08) !important;
        color: #FFFFFF !important;
    }
    section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #16A34A 0%, #22C55E 100%) !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
        box-shadow: 0 4px 12px rgba(22, 163, 74, 0.35) !important;
    }

    /* Main Content Green Action Buttons */
    .stApp [data-testid="stMain"] .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #16A34A 0%, #22C55E 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding: 0.62rem 1.25rem !important;
        box-shadow: 0 3px 10px rgba(22, 163, 74, 0.25) !important;
    }
    .stApp [data-testid="stMain"] .stButton > button[kind="primary"]:hover {
        background: linear-gradient(90deg, #15803D 0%, #16A34A 100%) !important;
    }
    .stApp [data-testid="stMain"] .stButton > button[kind="secondary"] {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 10px !important;
        font-weight: 500 !important;
    }

    /* White Cards */
    .ui-card {
        background: #FFFFFF;
        border-radius: 14px;
        padding: 1.25rem 1.35rem;
        border: 1px solid #E2E8F0;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
        margin-bottom: 1rem;
    }
    .kpi-card {
        background: #FFFFFF;
        border-radius: 14px;
        padding: 1.15rem 1.25rem;
        border: 1px solid #E2E8F0;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
        height: 100%;
    }
    .kpi-header {
        display: flex;
        align-items: center;
        gap: 0.65rem;
        margin-bottom: 0.55rem;
    }
    .kpi-icon {
        width: 36px;
        height: 36px;
        border-radius: 10px;
        background: #DCFCE7;
        color: #16A34A;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.1rem;
        font-weight: 700;
        flex-shrink: 0;
    }
    .kpi-title {
        font-size: 0.85rem;
        font-weight: 600;
        color: #334155;
        line-height: 1.25;
    }
    .kpi-value {
        font-size: 1.65rem;
        font-weight: 800;
        color: #0F172A;
        letter-spacing: -0.02em;
        margin: 0.25rem 0 0.35rem 0;
    }
    .kpi-sub {
        font-size: 0.8rem;
        color: #64748B;
        font-weight: 500;
    }
    .badge-green {
        display: inline-block;
        background: #DCFCE7;
        color: #15803D;
        font-weight: 700;
        font-size: 0.78rem;
        padding: 0.18rem 0.55rem;
        border-radius: 999px;
    }
    .badge-blue {
        display: inline-block;
        background: #E0F2FE;
        color: #0369A1;
        font-weight: 600;
        font-size: 0.78rem;
        padding: 0.18rem 0.55rem;
        border-radius: 999px;
    }
    .page-title {
        font-size: 1.85rem;
        font-weight: 800;
        color: #0F172A;
        margin-bottom: 0.15rem;
        letter-spacing: -0.02em;
    }
    .page-subtitle {
        font-size: 0.94rem;
        color: #475569;
        margin-bottom: 1.25rem;
    }
    .hero-estimate-box {
        background: linear-gradient(135deg, #F0FDF4 0%, #DCFCE7 100%);
        border: 1px solid #BBF7D0;
        border-radius: 14px;
        padding: 1.4rem 1.6rem;
        display: flex;
        align-items: center;
        gap: 1.2rem;
        margin-bottom: 1rem;
    }
    .hero-house-icon {
        width: 58px;
        height: 58px;
        border-radius: 14px;
        background: #FFFFFF;
        color: #16A34A;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.85rem;
        box-shadow: 0 2px 6px rgba(22, 163, 74, 0.15);
        flex-shrink: 0;
    }
    .hero-price {
        font-size: 2.3rem;
        font-weight: 800;
        color: #15803D;
        line-height: 1.1;
        margin: 0.25rem 0 0.4rem 0;
    }
    .info-banner {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 0.9rem 1.1rem;
        font-size: 0.83rem;
        color: #475569;
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }
    .insight-banner {
        background: #F0FDF4;
        border: 1px solid #BBF7D0;
        border-radius: 12px;
        padding: 0.95rem 1.2rem;
        font-size: 0.88rem;
        color: #1E293B;
    }
    .rank-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.62rem 0.2rem;
        border-bottom: 1px solid #F1F5F9;
    }
    .rank-row:last-child {
        border-bottom: none;
    }
    .rank-circle {
        width: 26px;
        height: 26px;
        border-radius: 50%;
        background: #DCFCE7;
        color: #15803D;
        font-weight: 700;
        font-size: 0.8rem;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        margin-right: 0.65rem;
    }
    .clean-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.88rem;
    }
    .clean-table th {
        text-align: left;
        padding: 0.7rem 0.65rem;
        color: #475569;
        font-weight: 700;
        border-bottom: 1px solid #E2E8F0;
        background: #F8FAFC;
    }
    .clean-table td {
        padding: 0.72rem 0.65rem;
        border-bottom: 1px solid #F1F5F9;
        color: #0F172A;
        font-weight: 500;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------- SIDEBAR NAVIGATION ----------------
with st.sidebar:
    st.markdown(
        """
        <div style="display:flex; align-items:center; gap:12px; padding: 0.2rem 0.4rem 1.4rem 0.4rem;">
            <div style="width:42px; height:42px; border-radius:10px; background:linear-gradient(135deg,#16A34A,#22C55E); display:flex; align-items:center; justify-content:center; font-size:1.35rem; color:white; flex-shrink:0;">
                🏠
            </div>
            <div style="color:#FFFFFF; font-weight:700; font-size:0.98rem; line-height:1.25;">
                Nigeria Property<br>Valuation &amp;<br>Forecast Advisor
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    nav_items = [
        ("Dashboard", "🏠  Dashboard"),
        ("Estimate Price", "🧮  Estimate Price"),
        ("Forecast Value", "📈  Forecast Value"),
        ("Market Insights", "📊  Market Insights"),
        ("Location Map", "📍  Location Map"),
        ("Compare Locations", "⚖️  Compare Locations"),
        ("Saved Analysis", "🔖  Saved Analysis"),
    ]

    for page_key, page_label in nav_items:
        btn_type = "primary" if st.session_state.active_page == page_key else "secondary"
        if st.button(page_label, key=f"nav_{page_key}", type=btn_type, use_container_width=True):
            st.session_state.active_page = page_key
            st.rerun()

    st.markdown("<div style='height: 3.5rem;'></div>", unsafe_allow_html=True)
    with st.expander("🔒 Operator Access", expanded=False):
        pin_input = st.text_input("Admin PIN", type="password", key="admin_pin_box", placeholder="Enter PIN")
        if pin_input == "2026":
            st.session_state.admin_unlocked = True
        if st.session_state.admin_unlocked:
            if st.button(
                "⚙️ Admin Controls",
                key="nav_admin",
                type="primary" if st.session_state.active_page == "Admin" else "secondary",
                use_container_width=True,
            ):
                st.session_state.active_page = "Admin"
                st.rerun()


def make_trend_chart(df: pd.DataFrame, height: int = 270) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["Year"],
            y=df["Average_Price"],
            mode="lines+markers",
            line=dict(color="#16A34A", width=3),
            marker=dict(size=7, color="#FFFFFF", line=dict(color="#16A34A", width=2.5)),
            fill="tozeroy",
            fillcolor="rgba(34, 197, 94, 0.14)",
            hovertemplate="Year %{x}: ₦%{y:,.0f}<extra></extra>",
        )
    )
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=15, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            tickmode="linear",
            dtick=1,
            showgrid=False,
            tickfont=dict(color="#475569", size=11),
        ),
        yaxis=dict(
            range=[0, 1_050_000_000],
            tickvals=[0, 200_000_000, 400_000_000, 600_000_000, 800_000_000, 1_000_000_000],
            ticktext=["₦0", "₦200M", "₦400M", "₦600M", "₦800M", "₦1.0B"],
            gridcolor="#E2E8F0",
            tickfont=dict(color="#475569", size=11),
        ),
        showlegend=False,
    )
    return fig


def build_nigeria_location_map(map_df: pd.DataFrame, sel_row: pd.Series, map_state: str) -> go.Figure:
    color_map = {
        "≥ ₦1.0B (Prime)": "#15803D",
        "₦500M – ₦999M": "#22C55E",
        "₦200M – ₦499M": "#4ADE80",
        "< ₦200M": "#86EFAC",
    }
    map_zoom = 5.3 if map_state == "All States + FCT" else 9.5
    map_center = {"lat": float(sel_row["lat"]), "lon": float(sel_row["lon"])}
    hover_cols = {
        "lat": False,
        "lon": False,
        "size": False,
        "band": False,
        "estimated_price": ":,.0f",
        "projected_2040": ":,.0f",
        "total_growth": ":.1f",
        "market_tier": True,
    }
    selected_hover = (
        f"<b>{sel_row['location_id']}</b><br>"
        f"Estimated Price: {fmt_naira(sel_row['estimated_price'])}<br>"
        f"Projected (2040): {fmt_naira(sel_row['projected_2040'])}<br>"
        f"Growth: +{sel_row['total_growth']:.1f}%<br>"
        f"Market Tier: {sel_row['market_tier']}<extra></extra>"
    )

    if hasattr(px, "scatter_map") and hasattr(go, "Scattermap"):
        fig = px.scatter_map(
            map_df,
            lat="lat",
            lon="lon",
            color="band",
            size="size",
            hover_name="location_id",
            hover_data=hover_cols,
            color_discrete_map=color_map,
            zoom=map_zoom,
            center=map_center,
            height=410,
        )
        fig.add_trace(
            go.Scattermap(
                lat=[float(sel_row["lat"])],
                lon=[float(sel_row["lon"])],
                mode="markers+text",
                marker=dict(size=18, color="#EF4444"),
                text=[f"📍 {sel_row['location_id']}"],
                textposition="top center",
                textfont=dict(size=12, color="#0F172A"),
                name="Selected Location",
                hovertemplate=selected_hover,
            )
        )
        fig.update_layout(
            map_style="carto-positron",
            margin=dict(l=0, r=0, t=0, b=0),
            showlegend=False,
        )
        return fig

    fig = px.scatter_mapbox(
        map_df,
        lat="lat",
        lon="lon",
        color="band",
        size="size",
        hover_name="location_id",
        hover_data=hover_cols,
        color_discrete_map=color_map,
        zoom=map_zoom,
        center=map_center,
        height=410,
    )
    fig.add_trace(
        go.Scattermapbox(
            lat=[float(sel_row["lat"])],
            lon=[float(sel_row["lon"])],
            mode="markers+text",
            marker=dict(size=18, color="#EF4444"),
            text=[f"📍 {sel_row['location_id']}"],
            textposition="top center",
            textfont=dict(size=12, color="#0F172A"),
            name="Selected Location",
            hovertemplate=selected_hover,
        )
    )
    fig.update_layout(
        mapbox_style="carto-positron",
        margin=dict(l=0, r=0, t=0, b=0),
        showlegend=False,
    )
    return fig


# =========================================================
# 1. DASHBOARD
# =========================================================
if st.session_state.active_page == "Dashboard":
    h_col1, h_col2 = st.columns([4, 1.2])
    with h_col1:
        st.markdown('<div class="page-title">Welcome to the Property Intelligence Dashboard</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="page-subtitle">A snapshot of Nigeria\'s property market, price trends and growth opportunities.</div>',
            unsafe_allow_html=True,
        )
    with h_col2:
        market_view = st.selectbox("Market View", ["2026", "2025", "Last 5 Years"], label_visibility="collapsed")

    # 4 KPI Cards
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            """
            <div class="kpi-card">
                <div class="kpi-header">
                    <div class="kpi-icon">🏠</div>
                    <div class="kpi-title">Average Property Price<br>(Prime City Core)</div>
                </div>
                <div class="kpi-value">₦820,000,000</div>
                <div><span class="badge-green">↗ +12.4% YoY</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            """
            <div class="kpi-card">
                <div class="kpi-header">
                    <div class="kpi-icon">🪙</div>
                    <div class="kpi-title">Est. Gross Rental Yield</div>
                </div>
                <div class="kpi-value">5.5%</div>
                <div class="kpi-sub">Annual yield benchmark</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            """
            <div class="kpi-card">
                <div class="kpi-header">
                    <div class="kpi-icon">🗄️</div>
                    <div class="kpi-title">Data Coverage</div>
                </div>
                <div class="kpi-value">High</div>
                <div class="kpi-sub">36 States + FCT</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            """
            <div class="kpi-card">
                <div class="kpi-header">
                    <div class="kpi-icon">📈</div>
                    <div class="kpi-title">Forecast Horizon</div>
                </div>
                <div class="kpi-value">Up to 2040</div>
                <div class="kpi-sub">Multi-scenario projection</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

    # Middle Row: Price Trend Chart + Top Growth Locations
    mid_left, mid_right = st.columns([1.85, 1.15])
    with mid_left:
        st.markdown(
            '<div class="ui-card"><div style="font-size:1.08rem; font-weight:700; color:#0F172A; margin-bottom:0.4rem;">Nigeria Property Price Trend (National Average)</div>',
            unsafe_allow_html=True,
        )
        trend_df = get_historical_trend(market_view)
        st.plotly_chart(make_trend_chart(trend_df, height=255), use_container_width=True, config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

    with mid_right:
        top_locs = get_top_growth_locations()
        rows_html = ""
        for item in top_locs:
            rows_html += f"""
            <div class="rank-row">
                <div><span class="rank-circle">{item['rank']}</span><span style="font-weight:600; color:#0F172A;">{item['label']}</span></div>
                <div style="font-weight:700; color:#16A34A;">+{item['yoy']:.1f}%</div>
            </div>
            """
        st.markdown(
            f"""
            <div class="ui-card" style="height:100%;">
                <div style="font-size:1.08rem; font-weight:700; color:#0F172A; margin-bottom:0.65rem;">🏆 Top Growth Locations (YoY)</div>
                {rows_html}
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Bottom Quick Property Estimate Card
    st.markdown(
        """
        <div class="ui-card" style="margin-bottom:0.5rem;">
            <div style="font-size:1.1rem; font-weight:700; color:#0F172A;">Quick Property Estimate</div>
            <div style="font-size:0.86rem; color:#64748B; margin-bottom:0.2rem;">Get an estimated market value for a property in any location.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    q1, q2, q3, q4 = st.columns([1.2, 1.2, 1.2, 1.0])
    with q1:
        q_state = st.selectbox("State / FCT", get_states(), index=get_states().index(st.session_state.sel_state), key="dash_state")
    with q2:
        areas_list = get_areas_for_state(q_state)
        default_area_idx = areas_list.index(st.session_state.sel_area) if st.session_state.sel_area in areas_list else 0
        q_area = st.selectbox("Area / Community", areas_list, index=default_area_idx, key="dash_area")
    with q3:
        prop_list = list(PROPERTY_TYPE_MULTIPLIERS.keys())
        q_prop = st.selectbox("Property Type", prop_list, index=prop_list.index(st.session_state.sel_prop), key="dash_prop")
    with q4:
        st.markdown("<div style='height:1.72rem;'></div>", unsafe_allow_html=True)
        if st.button("🧮 Get Estimate →", type="primary", use_container_width=True, key="dash_get_est"):
            st.session_state.sel_state = q_state
            st.session_state.sel_area = q_area
            st.session_state.sel_prop = q_prop
            st.session_state.active_page = "Estimate Price"
            st.rerun()


# =========================================================
# 2. ESTIMATE PRICE
# =========================================================
elif st.session_state.active_page == "Estimate Price":
    st.markdown('<div class="page-title">Estimate Property Price</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-subtitle">Get an estimated market value for a property based on location, property type and current market data.</div>',
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([1.05, 1.95])

    with left_col:
        st.markdown(
            '<div class="ui-card"><div style="font-size:1.05rem; font-weight:700; color:#0F172A; margin-bottom:0.75rem;">📋 Property Details</div>',
            unsafe_allow_html=True,
        )
        e_state = st.selectbox("State / FCT", get_states(), index=get_states().index(st.session_state.sel_state), key="est_state")
        e_areas = get_areas_for_state(e_state)
        e_area_idx = e_areas.index(st.session_state.sel_area) if st.session_state.sel_area in e_areas else 0
        e_area = st.selectbox("Area / Community", e_areas, index=e_area_idx, key="est_area")
        prop_types = list(PROPERTY_TYPE_MULTIPLIERS.keys())
        e_prop = st.selectbox("Property Type", prop_types, index=prop_types.index(st.session_state.sel_prop), key="est_prop")

        if st.button("🧮 Get Estimate", type="primary", use_container_width=True, key="est_btn"):
            st.session_state.sel_state = e_state
            st.session_state.sel_area = e_area
            st.session_state.sel_prop = e_prop

        st.markdown("</div>", unsafe_allow_html=True)

    metrics = get_location_metrics(e_state, e_area, e_prop)

    with right_col:
        st.markdown(
            f"""
            <div class="ui-card">
                <div class="hero-estimate-box">
                    <div class="hero-house-icon">🏠</div>
                    <div>
                        <div style="font-size:0.9rem; font-weight:600; color:#334155;">Estimated Property Value (Current)</div>
                        <div class="hero-price">{fmt_naira(metrics['estimated_price'])}</div>
                        <div style="font-size:0.9rem; color:#334155; font-weight:500;">
                            {metrics['property_type']} &bull; {metrics['area']}, {metrics['state']}
                            &nbsp;&nbsp;<span class="badge-green">{metrics['market_tier']}</span>
                        </div>
                    </div>
                </div>
            """,
            unsafe_allow_html=True,
        )

        m1, m2, m3 = st.columns(3)
        with m1:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-header"><div class="kpi-icon">🪙</div><div class="kpi-title">Est. Gross Rental Yield</div></div>
                    <div class="kpi-value">{metrics['rental_yield']*100:.1f}%</div>
                    <div class="kpi-sub">Annual yield benchmark</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with m2:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-header"><div class="kpi-icon">📊</div><div class="kpi-title">Market Tier</div></div>
                    <div class="kpi-value" style="font-size:1.3rem;">{metrics['market_tier']}</div>
                    <div class="kpi-sub">High-value, high-demand area</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with m3:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-header"><div class="kpi-icon">🛡️</div><div class="kpi-title">Data Confidence</div></div>
                    <div class="kpi-value" style="font-size:1.35rem;">{metrics['confidence']}</div>
                    <div class="kpi-sub">Based on current market data</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(
            """
            <div class="info-banner" style="margin-top:0.85rem;">
                <span style="font-size:1.15rem;">ℹ️</span>
                <div>This is a model-generated estimate based on market data and location factors.<br>It is not a guarantee of future selling price.</div>
            </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        s_col1, _ = st.columns([1.3, 2.7])
        with s_col1:
            if st.button("🔖 Save This Valuation", type="secondary", use_container_width=True, key="save_val_btn"):
                save_analysis(
                    analysis_type="Valuation",
                    state=metrics["state"],
                    area=metrics["area"],
                    property_type=metrics["property_type"],
                    current_price=metrics["estimated_price"],
                    rental_yield=round(metrics["rental_yield"] * 100, 1),
                    market_tier=metrics["market_tier"],
                )
                st.success("Valuation saved to Saved Analysis.")


# =========================================================
# 3. FORECAST VALUE
# =========================================================
elif st.session_state.active_page == "Forecast Value":
    st.markdown('<div class="page-title">Forecast Property Value</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-subtitle">Estimate how a property\'s value may change over time using different growth scenarios.</div>',
        unsafe_allow_html=True,
    )

    f_left, f_right = st.columns([1.05, 2.05])

    with f_left:
        st.markdown(
            '<div class="ui-card"><div style="font-size:1.05rem; font-weight:700; color:#0F172A; margin-bottom:0.75rem;">🎛️ Forecast Parameters</div>',
            unsafe_allow_html=True,
        )
        f_state = st.selectbox("State / FCT", get_states(), index=get_states().index(st.session_state.sel_state), key="fc_state")
        f_areas = get_areas_for_state(f_state)
        f_area_idx = f_areas.index(st.session_state.sel_area) if st.session_state.sel_area in f_areas else 0
        f_area = st.selectbox("Area / Community", f_areas, index=f_area_idx, key="fc_area")
        prop_types = list(PROPERTY_TYPE_MULTIPLIERS.keys())
        f_prop = st.selectbox("Property Type", prop_types, index=prop_types.index(st.session_state.sel_prop), key="fc_prop")

        yr_c1, yr_c2 = st.columns(2)
        with yr_c1:
            acq_year = st.selectbox("Acquisition Year", [2024, 2025, 2026, 2027, 2028], index=2, key="fc_acq")
        with yr_c2:
            target_options = [y for y in range(2030, 2051) if y > acq_year]
            default_tgt_idx = target_options.index(2040) if 2040 in target_options else 0
            tgt_year = st.selectbox("Target Year", target_options, index=default_tgt_idx, key="fc_tgt")

        scenario_mode = st.radio(
            "Forecast Scenario",
            ["All Scenarios", "Base Only", "Custom"],
            horizontal=True,
            key="fc_scenario",
        )
        custom_rate = None
        if scenario_mode == "Custom":
            custom_pct = st.slider("Custom Annual Growth Rate (%)", min_value=3.0, max_value=20.0, value=10.8, step=0.2)
            custom_rate = custom_pct / 100.0

        st.button("▶ Run Forecast", type="primary", use_container_width=True, key="fc_run_btn")
        st.markdown("</div>", unsafe_allow_html=True)

    fc = forecast_property_values(f_state, f_area, f_prop, acq_year, tgt_year, custom_rate)

    with f_right:
        top_a, top_b = st.columns([1.85, 1.15])
        with top_a:
            st.markdown(
                f"""
                <div class="ui-card" style="background:linear-gradient(135deg,#F0FDF4 0%,#FFFFFF 100%); border-color:#BBF7D0;">
                    <div style="display:flex; align-items:center; gap:1rem;">
                        <div class="hero-house-icon">🏠</div>
                        <div>
                            <div style="font-size:0.88rem; font-weight:600; color:#334155;">Projected Property Value ({tgt_year})</div>
                            <div style="font-size:2.05rem; font-weight:800; color:#15803D; line-height:1.15; margin:0.2rem 0;">{fmt_naira(fc['projected_base'])}</div>
                            <span class="badge-green">↗ +{fc['total_growth_pct']:.1f}% over {fc['years_covered']} years</span>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with top_b:
            st.markdown(
                f"""
                <div class="ui-card" style="padding:0.95rem 1.15rem;">
                    <div style="display:flex; align-items:center; gap:0.7rem; margin-bottom:0.75rem;">
                        <div class="kpi-icon">📅</div>
                        <div>
                            <div style="font-size:0.8rem; color:#64748B; font-weight:600;">Years Covered</div>
                            <div style="font-size:1.18rem; font-weight:800; color:#0F172A;">{fc['years_covered']} Years</div>
                        </div>
                    </div>
                    <div style="display:flex; align-items:center; gap:0.7rem;">
                        <div class="kpi-icon">📊</div>
                        <div>
                            <div style="font-size:0.8rem; color:#64748B; font-weight:600;">Annualised Growth Rate</div>
                            <div style="font-size:1.18rem; font-weight:800; color:#0F172A;">{fc['annualised_growth_pct']:.1f}%</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(
            '<div class="ui-card"><div style="font-size:1.05rem; font-weight:700; color:#0F172A; margin-bottom:0.4rem;">📈 Property Value Forecast</div>',
            unsafe_allow_html=True,
        )
        c_chart, c_leg = st.columns([2.0, 1.0])
        with c_chart:
            df_s = fc["series"]
            fig_fc = go.Figure()
            if scenario_mode in ["All Scenarios", "Custom"]:
                fig_fc.add_trace(
                    go.Scatter(
                        x=df_s["Year"],
                        y=df_s["Optimistic"],
                        name="Optimistic",
                        mode="lines+markers",
                        line=dict(color="#16A34A", width=2.8),
                        marker=dict(size=6, color="#FFFFFF", line=dict(color="#16A34A", width=2)),
                    )
                )
            fig_fc.add_trace(
                go.Scatter(
                    x=df_s["Year"],
                    y=df_s["Base Estimate"],
                    name="Base Estimate",
                    mode="lines+markers",
                    line=dict(color="#2563EB", width=2.8),
                    marker=dict(size=6, color="#FFFFFF", line=dict(color="#2563EB", width=2)),
                )
            )
            if scenario_mode in ["All Scenarios", "Custom"]:
                fig_fc.add_trace(
                    go.Scatter(
                        x=df_s["Year"],
                        y=df_s["Conservative"],
                        name="Conservative",
                        mode="lines+markers",
                        line=dict(color="#7C3AED", width=2.8),
                        marker=dict(size=6, color="#FFFFFF", line=dict(color="#7C3AED", width=2)),
                        fill="tozeroy",
                        fillcolor="rgba(124, 58, 237, 0.08)",
                    )
                )

            max_y = (
                max(float(df_s["Optimistic"].max()) * 1.12, 5_000_000_000.0)
                if fc["projected_optimistic"] > 2_000_000_000
                else float(df_s["Optimistic"].max()) * 1.15
            )
            fig_fc.update_layout(
                height=265,
                margin=dict(l=10, r=10, t=10, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                showlegend=False,
                xaxis=dict(showgrid=False, tickfont=dict(color="#475569", size=11)),
                yaxis=dict(
                    range=[0, max_y],
                    gridcolor="#E2E8F0",
                    tickformat=",.2s",
                    tickprefix="₦",
                    tickfont=dict(color="#475569", size=11),
                ),
            )
            st.plotly_chart(fig_fc, use_container_width=True, config={"displayModeBar": False})

        with c_leg:
            st.markdown(
                f"""
                <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-radius:10px; padding:0.7rem 0.85rem; margin-bottom:0.55rem;">
                    <div style="font-size:0.82rem; font-weight:600; color:#334155;"><span style="color:#16A34A;">●</span> Optimistic</div>
                    <div style="font-size:1.05rem; font-weight:800; color:#0F172A; margin-top:0.15rem;">{fmt_naira(fc['projected_optimistic'])}</div>
                </div>
                <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-radius:10px; padding:0.7rem 0.85rem; margin-bottom:0.55rem;">
                    <div style="font-size:0.82rem; font-weight:600; color:#334155;"><span style="color:#2563EB;">●</span> Base Estimate</div>
                    <div style="font-size:1.05rem; font-weight:800; color:#0F172A; margin-top:0.15rem;">{fmt_naira(fc['projected_base'])}</div>
                </div>
                <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-radius:10px; padding:0.7rem 0.85rem;">
                    <div style="font-size:0.82rem; font-weight:600; color:#334155;"><span style="color:#7C3AED;">●</span> Conservative</div>
                    <div style="font-size:1.05rem; font-weight:800; color:#0F172A; margin-top:0.15rem;">{fmt_naira(fc['projected_conservative'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown(
            """
            <div class="info-banner">
                <span style="font-size:1.15rem;">ℹ️</span>
                <div>This is a model-generated forecast based on historical trends and market assumptions.<br>It is not a guaranteed future value and actual prices may vary due to market, economic and location factors.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)
        if st.button("🔖 Save This Forecast", type="secondary", key="save_fc_btn"):
            m = fc["metrics"]
            save_analysis(
                analysis_type="Forecast",
                state=m["state"],
                area=m["area"],
                property_type=m["property_type"],
                current_price=fc["start_price"],
                projected_price=fc["projected_base"],
                total_growth=fc["total_growth_pct"],
                target_year=tgt_year,
                rental_yield=round(m["rental_yield"] * 100, 1),
                market_tier=m["market_tier"],
            )
            st.success("Forecast saved to Saved Analysis.")


# =========================================================
# 4. MARKET INSIGHTS
# =========================================================
elif st.session_state.active_page == "Market Insights":
    mi_h1, mi_h2 = st.columns([4, 1.2])
    with mi_h1:
        st.markdown('<div class="page-title">Market Insights</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="page-subtitle">Key trends, price movements and growth opportunities in Nigeria\'s property market.</div>',
            unsafe_allow_html=True,
        )
    with mi_h2:
        mi_view = st.selectbox("Market View", ["2026", "2025", "Last 5 Years"], key="mi_view", label_visibility="collapsed")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            """
            <div class="kpi-card">
                <div class="kpi-header"><div class="kpi-icon">🏠</div><div class="kpi-title">Avg. Property Price<br>(National)</div></div>
                <div class="kpi-value">₦820,000,000</div>
                <span class="badge-green">↗ +12.4% YoY</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="kpi-card">
                <div class="kpi-header"><div class="kpi-icon">🪙</div><div class="kpi-title">Est. Rental Yield</div></div>
                <div class="kpi-value">5.5%</div>
                <div class="kpi-sub">Annual yield benchmark</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
            <div class="kpi-card">
                <div class="kpi-header"><div class="kpi-icon">📍</div><div class="kpi-title">Highest Growth Location</div></div>
                <div class="kpi-value" style="font-size:1.38rem;">Asokoro (FCT)</div>
                <span class="badge-green">↑ +18.2% YoY</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            """
            <div class="kpi-card">
                <div class="kpi-header"><div class="kpi-icon">📈</div><div class="kpi-title">Market Outlook</div></div>
                <div class="kpi-value" style="font-size:1.45rem;">Positive</div>
                <div class="kpi-sub">Steady growth expected</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

    r2_left, r2_right = st.columns([1.65, 1.35])
    with r2_left:
        st.markdown(
            '<div class="ui-card"><div style="font-size:1.05rem; font-weight:700; color:#0F172A; margin-bottom:0.35rem;">Property Price Trend (National Average)</div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(make_trend_chart(get_historical_trend(mi_view), height=235), use_container_width=True, config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

    with r2_right:
        st.markdown(
            '<div class="ui-card"><div style="font-size:1.05rem; font-weight:700; color:#0F172A; margin-bottom:0.35rem;">Price Growth by Market Tier (YoY)</div>',
            unsafe_allow_html=True,
        )
        tiers_df = pd.DataFrame(
            {
                "Tier": ["Emerging", "Secondary / Suburban", "Urban Core", "Prime City Core"],
                "Growth": [6.3, 8.1, 10.9, 14.6],
                "Color": ["#BBF7D0", "#86EFAC", "#22C55E", "#16A34A"],
            }
        )
        fig_bar = go.Figure(
            go.Bar(
                x=tiers_df["Growth"],
                y=tiers_df["Tier"],
                orientation="h",
                marker=dict(color=tiers_df["Color"]),
                text=[f"+{g:.1f}%" for g in tiers_df["Growth"]],
                textposition="outside",
                textfont=dict(color="#15803D", size=12),
            )
        )
        fig_bar.update_layout(
            height=235,
            margin=dict(l=10, r=45, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(visible=False, range=[0, 18]),
            yaxis=dict(tickfont=dict(color="#0F172A", size=12)),
        )
        st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

    r3_left, r3_right = st.columns([1.65, 1.35])
    with r3_left:
        top_locs = get_top_growth_locations()
        t_rows = ""
        for item in top_locs:
            t_rows += f"""
            <tr>
                <td><span class="rank-circle">{item['rank']}</span></td>
                <td style="font-weight:600;">{item['label']}</td>
                <td>{fmt_naira(item['price'])}</td>
                <td style="color:#16A34A; font-weight:700;">+{item['yoy']:.1f}%</td>
            </tr>
            """
        st.markdown(
            f"""
            <div class="ui-card">
                <div style="font-size:1.05rem; font-weight:700; color:#0F172A; margin-bottom:0.65rem;">🏆 Top Growth Locations (YoY)</div>
                <table class="clean-table">
                    <thead>
                        <tr><th>#</th><th>Location</th><th>Est. Price (Current)</th><th>YoY Growth</th></tr>
                    </thead>
                    <tbody>{t_rows}</tbody>
                </table>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with r3_right:
        st.markdown(
            """
            <div class="ui-card" style="height:100%;">
                <div style="font-size:1.05rem; font-weight:700; color:#0F172A; margin-bottom:0.85rem;">🎯 Key Takeaways</div>
                <div style="display:flex; gap:0.75rem; margin-bottom:0.9rem; align-items:flex-start;">
                    <span style="color:#16A34A; font-size:1.15rem;">✔</span>
                    <div style="font-size:0.9rem; color:#1E293B; line-height:1.45;">Property prices are on a steady upward trend, with an average national increase of <b>12.4% YoY</b>.</div>
                </div>
                <div style="display:flex; gap:0.75rem; margin-bottom:0.9rem; align-items:flex-start;">
                    <span style="color:#16A34A; font-size:1.15rem;">✔</span>
                    <div style="font-size:0.9rem; color:#1E293B; line-height:1.45;">Prime locations (e.g., <b>Asokoro, Ikoyi, Maitama</b>) continue to record the strongest growth.</div>
                </div>
                <div style="display:flex; gap:0.75rem; align-items:flex-start;">
                    <span style="color:#16A34A; font-size:1.15rem;">✔</span>
                    <div style="font-size:0.9rem; color:#1E293B; line-height:1.45;">Rental yields remain attractive at <b>~5.5%</b>, supporting long-term investment potential.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# =========================================================
# 5. LOCATION MAP
# =========================================================
elif st.session_state.active_page == "Location Map":
    st.markdown('<div class="page-title">Location Map</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Explore property values and growth potential across Nigeria.</div>', unsafe_allow_html=True)

    f1, f2, f3 = st.columns(3)
    with f1:
        map_state = st.selectbox("State / FCT", ["All States + FCT"] + get_states(), key="map_state")
    with f2:
        map_prop = st.selectbox("Property Type", list(PROPERTY_TYPE_MULTIPLIERS.keys()), key="map_prop")
    with f3:
        map_metric = st.selectbox("View By", ["Estimated Price", "Projected Value (2040)", "Total Growth (%)"], key="map_view_by")

    map_df = build_all_locations_map_df(map_state, map_prop)

    loc_options = map_df["location_id"].tolist()
    default_loc = "Asokoro, FCT Abuja" if "Asokoro, FCT Abuja" in loc_options else loc_options[0]
    selected_loc_id = st.selectbox("Inspect Location on Map", loc_options, index=loc_options.index(default_loc), key="map_selected_loc")
    sel_row = map_df[map_df["location_id"] == selected_loc_id].iloc[0]

    m_left, m_right = st.columns([2.05, 1.0])
    with m_left:
        st.markdown('<div class="ui-card" style="padding:0.75rem;">', unsafe_allow_html=True)
        fig_map = build_nigeria_location_map(map_df, sel_row, map_state)
        st.plotly_chart(fig_map, use_container_width=True, config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

    with m_right:
        st.markdown(
            f"""
            <div class="ui-card" style="height:100%;">
                <div style="display:inline-block; background:#DCFCE7; color:#15803D; font-weight:700; font-size:0.8rem; padding:0.25rem 0.65rem; border-radius:8px; margin-bottom:0.55rem;">
                    📍 Location Highlights
                </div>
                <div style="font-size:1.25rem; font-weight:800; color:#0F172A; margin-bottom:0.9rem;">{sel_row['location_id']}</div>
                <div style="margin-bottom:0.85rem;">
                    <div style="font-size:0.8rem; color:#64748B; font-weight:600;">Estimated Property Price</div>
                    <div style="font-size:1.35rem; font-weight:800; color:#0F172A;">{fmt_naira(sel_row['estimated_price'])}</div>
                </div>
                <div style="margin-bottom:0.85rem;">
                    <div style="font-size:0.8rem; color:#64748B; font-weight:600;">Projected Value (2040)</div>
                    <div style="font-size:1.25rem; font-weight:800; color:#0F172A;">{fmt_naira(sel_row['projected_2040'])}</div>
                </div>
                <div style="margin-bottom:0.85rem;">
                    <div style="font-size:0.8rem; color:#64748B; font-weight:600;">Total Growth</div>
                    <div style="font-size:1.22rem; font-weight:800; color:#16A34A;">+{sel_row['total_growth']:.1f}%</div>
                </div>
                <div style="margin-bottom:0.85rem;">
                    <div style="font-size:0.8rem; color:#64748B; font-weight:600;">Est. Rental Yield</div>
                    <div style="font-size:1.22rem; font-weight:800; color:#0F172A;">{sel_row['rental_yield']:.1f}%</div>
                </div>
                <div>
                    <div style="font-size:0.8rem; color:#64748B; font-weight:600; margin-bottom:0.25rem;">Market Tier</div>
                    <span class="badge-green">{sel_row['market_tier']}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        f"""
        <div class="ui-card" style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; padding:0.85rem 1.25rem;">
            <div style="font-weight:700; color:#0F172A; font-size:0.9rem;">Estimated Property Price ({map_prop})</div>
            <div style="display:flex; flex-wrap:wrap; gap:1.3rem; font-size:0.85rem; font-weight:600; color:#334155;">
                <span><span style="display:inline-block;width:13px;height:13px;background:#15803D;border-radius:3px;margin-right:6px;"></span>≥ ₦1.0B (Prime)</span>
                <span><span style="display:inline-block;width:13px;height:13px;background:#22C55E;border-radius:3px;margin-right:6px;"></span>₦500M – ₦999M</span>
                <span><span style="display:inline-block;width:13px;height:13px;background:#86EFAC;border-radius:3px;margin-right:6px;"></span>₦200M – ₦499M</span>
                <span><span style="display:inline-block;width:13px;height:13px;background:#DCFCE7;border-radius:3px;margin-right:6px;"></span>&lt; ₦200M</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# 6. COMPARE LOCATIONS
# =========================================================
elif st.session_state.active_page == "Compare Locations":
    st.markdown('<div class="page-title">Compare Locations</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Analyse and compare property markets across multiple locations.</div>', unsafe_allow_html=True)

    all_loc_pairs = []
    loc_lookup = {}
    for st_name in get_states():
        for ar_name in get_areas_for_state(st_name):
            short_st = "FCT" if st_name == "FCT Abuja" else st_name
            lbl = f"{ar_name} ({short_st})"
            all_loc_pairs.append(lbl)
            loc_lookup[lbl] = (st_name, ar_name)

    default_comp = [x for x in ["Asokoro (FCT)", "Ikoyi (Lagos)", "Maitama (FCT)"] if x in all_loc_pairs]

    cc1, cc2, cc3, cc4 = st.columns([2.2, 1.1, 0.9, 0.8])
    with cc1:
        chosen_locs = st.multiselect("Select Locations (up to 4)", all_loc_pairs, default=default_comp, max_selections=4, key="comp_locs")
    with cc2:
        comp_prop = st.selectbox("Property Type", list(PROPERTY_TYPE_MULTIPLIERS.keys()), key="comp_prop")
    with cc3:
        comp_year = st.selectbox("Target Year", [2030, 2035, 2040, 2045], index=2, key="comp_year")
    with cc4:
        st.markdown("<div style='height:1.72rem;'></div>", unsafe_allow_html=True)
        st.button("📊 Compare", type="primary", use_container_width=True, key="comp_btn")

    if not chosen_locs:
        st.warning("Select at least one location above to compare.")
    else:
        comp_results = []
        for lbl in chosen_locs:
            st_n, ar_n = loc_lookup[lbl]
            fc = forecast_property_values(st_n, ar_n, comp_prop, 2026, comp_year)
            m = fc["metrics"]
            comp_results.append(
                {
                    "label": lbl,
                    "current_price": fc["start_price"],
                    "projected_price": fc["projected_base"],
                    "total_growth": fc["total_growth_pct"],
                    "annual_growth": fc["annualised_growth_pct"],
                    "rental_yield": round(m["rental_yield"] * 100, 1),
                    "market_tier": m["market_tier"],
                    "series": fc["series"],
                }
            )

        best_growth_item = max(comp_results, key=lambda x: x["total_growth"])
        best_yield_item = max(comp_results, key=lambda x: x["rental_yield"])
        avg_yield = sum(x["rental_yield"] for x in comp_results) / len(comp_results)
        prime_count = sum(1 for x in comp_results if x["market_tier"] == "Prime City Core")

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-header"><div class="kpi-icon">📍</div><div class="kpi-value" style="font-size:1.35rem; margin:0;">{len(comp_results)} Locations</div></div>
                    <div class="kpi-sub">Selected for comparison</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k2:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-header"><div class="kpi-icon">↗</div><div class="kpi-value" style="font-size:1.35rem; color:#16A34A; margin:0;">+{best_growth_item['total_growth']:.1f}%</div></div>
                    <div class="kpi-sub">Highest total growth ({best_growth_item['label'].split(' ')[0]})</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k3:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-header"><div class="kpi-icon">🪙</div><div class="kpi-value" style="font-size:1.35rem; margin:0;">{avg_yield:.1f}%</div></div>
                    <div class="kpi-sub">Average rental yield</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k4:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-header"><div class="kpi-icon">📊</div><div class="kpi-value" style="font-size:1.25rem; margin:0;">Prime City Core</div></div>
                    <div class="kpi-sub">Top market tier ({prime_count} locations)</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

        cl_left, cl_right = st.columns([1.65, 1.35])
        with cl_left:
            rows_html = ""
            for r in comp_results:
                badge_cls = "badge-green" if r["market_tier"] == "Prime City Core" else "badge-blue"
                rows_html += f"""
                <tr>
                    <td style="font-weight:700;">📍 {r['label']}</td>
                    <td>{fmt_naira(r['current_price'])}</td>
                    <td>{fmt_naira(r['projected_price'])}</td>
                    <td style="color:#16A34A; font-weight:700;">+{r['total_growth']:.1f}%</td>
                    <td>{r['annual_growth']:.1f}%</td>
                    <td>{r['rental_yield']:.1f}%</td>
                    <td><span class="{badge_cls}">{r['market_tier']}</span></td>
                </tr>
                """
            st.markdown(
                f"""
                <div class="ui-card">
                    <div style="font-size:1.05rem; font-weight:700; color:#0F172A; margin-bottom:0.65rem;">📊 Location Comparison – {comp_prop}</div>
                    <table class="clean-table">
                        <thead>
                            <tr>
                                <th>Location</th>
                                <th>Current Price (₦)</th>
                                <th>Projected Price (₦, {comp_year})</th>
                                <th>Total Growth</th>
                                <th>Annualised Growth</th>
                                <th>Rental Yield</th>
                                <th>Market Tier</th>
                            </tr>
                        </thead>
                        <tbody>{rows_html}</tbody>
                    </table>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with cl_right:
            st.markdown(
                '<div class="ui-card"><div style="font-size:1.05rem; font-weight:700; color:#0F172A; margin-bottom:0.35rem;">📈 Projected Property Value Comparison</div>',
                unsafe_allow_html=True,
            )
            palette = ["#2563EB", "#16A34A", "#7C3AED", "#F59E0B"]
            fig_comp = go.Figure()
            for idx, r in enumerate(comp_results):
                s_df = r["series"]
                fig_comp.add_trace(
                    go.Scatter(
                        x=s_df["Year"],
                        y=s_df["Base Estimate"],
                        name=r["label"],
                        mode="lines+markers",
                        line=dict(color=palette[idx % len(palette)], width=2.6),
                        marker=dict(size=6, color="#FFFFFF", line=dict(color=palette[idx % len(palette)], width=2)),
                    )
                )
            fig_comp.update_layout(
                height=265,
                margin=dict(l=10, r=10, t=10, b=35),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                legend=dict(orientation="h", yanchor="bottom", y=-0.28, xanchor="center", x=0.5),
                xaxis=dict(showgrid=False, tickfont=dict(color="#475569", size=11)),
                yaxis=dict(gridcolor="#E2E8F0", tickformat=",.2s", tickprefix="₦", tickfont=dict(color="#475569", size=11)),
            )
            st.plotly_chart(fig_comp, use_container_width=True, config={"displayModeBar": False})
            st.markdown("</div>", unsafe_allow_html=True)

        b_left, b_right = st.columns([3.2, 1.0])
        with b_left:
            st.markdown(
                f"""
                <div class="insight-banner">
                    💡 <b>Key Insight:</b> &nbsp; <b>{best_growth_item['label']}</b> shows the highest projected appreciation (<b>+{best_growth_item['total_growth']:.1f}%</b>), while <b>{best_yield_item['label']}</b> offers the highest estimated rental yield (<b>{best_yield_item['rental_yield']:.1f}%</b>).
                </div>
                """,
                unsafe_allow_html=True,
            )
        with b_right:
            export_df = pd.DataFrame(
                [
                    {
                        "Location": r["label"],
                        "Property Type": comp_prop,
                        "Current Price (NGN)": r["current_price"],
                        f"Projected Price {comp_year} (NGN)": r["projected_price"],
                        "Total Growth (%)": r["total_growth"],
                        "Annualised Growth (%)": r["annual_growth"],
                        "Rental Yield (%)": r["rental_yield"],
                        "Market Tier": r["market_tier"],
                    }
                    for r in comp_results
                ]
            )
            st.download_button(
                "📥 Export Comparison",
                data=export_df.to_csv(index=False).encode("utf-8"),
                file_name="nigeria_property_comparison.csv",
                mime="text/csv",
                use_container_width=True,
            )


# =========================================================
# 7. SAVED ANALYSIS
# =========================================================
elif st.session_state.active_page == "Saved Analysis":
    sh1, sh2 = st.columns([4, 1.1])
    with sh1:
        st.markdown('<div class="page-title">Saved Analysis</div>', unsafe_allow_html=True)
        st.markdown('<div class="page-subtitle">View, manage and revisit your saved property estimates and forecasts.</div>', unsafe_allow_html=True)
    with sh2:
        if st.button("＋ New Analysis", type="primary", use_container_width=True, key="saved_new_btn"):
            st.session_state.active_page = "Estimate Price"
            st.rerun()

    records = fetch_saved_analyses()
    total_cnt = len(records)
    val_cnt = sum(1 for r in records if r["analysis_type"] == "Valuation")
    fc_cnt = sum(1 for r in records if r["analysis_type"] == "Forecast")

    sk1, sk2, sk3 = st.columns(3)
    with sk1:
        st.markdown(
            f"""
            <div class="kpi-card" style="display:flex; align-items:center; gap:1rem;">
                <div class="kpi-icon" style="width:44px; height:44px; font-size:1.3rem;">📚</div>
                <div>
                    <div class="kpi-title">Total Saved Analyses</div>
                    <div class="kpi-value" style="margin:0;">{total_cnt}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with sk2:
        st.markdown(
            f"""
            <div class="kpi-card" style="display:flex; align-items:center; gap:1rem;">
                <div class="kpi-icon" style="width:44px; height:44px; font-size:1.3rem;">🏠</div>
                <div>
                    <div class="kpi-title">Valuations</div>
                    <div class="kpi-value" style="margin:0;">{val_cnt}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with sk3:
        st.markdown(
            f"""
            <div class="kpi-card" style="display:flex; align-items:center; gap:1rem;">
                <div class="kpi-icon" style="width:44px; height:44px; font-size:1.3rem;">📈</div>
                <div>
                    <div class="kpi-title">Forecasts</div>
                    <div class="kpi-value" style="margin:0;">{fc_cnt}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    fc1, fc2, fc3 = st.columns([1.6, 1.5, 1.2])
    with fc1:
        filter_tab = st.radio(
            "Filter",
            [f"All Analyses ({total_cnt})", f"Valuations ({val_cnt})", f"Forecasts ({fc_cnt})"],
            horizontal=True,
            label_visibility="collapsed",
        )
    with fc2:
        search_q = st.text_input("Search", placeholder="🔍 Search by location, property type...", label_visibility="collapsed")
    with fc3:
        sort_by = st.selectbox(
            "Sort By",
            ["Date Saved (Newest)", "Current Price (High to Low)", "Total Growth (Highest)"],
            label_visibility="collapsed",
        )

    filtered = records
    if filter_tab.startswith("Valuations"):
        filtered = [r for r in filtered if r["analysis_type"] == "Valuation"]
    elif filter_tab.startswith("Forecasts"):
        filtered = [r for r in filtered if r["analysis_type"] == "Forecast"]

    if search_q.strip():
        q_low = search_q.strip().lower()
        filtered = [
            r for r in filtered
            if q_low in f"{r['area']} {r['state']} {r['property_type']}".lower()
        ]

    if sort_by == "Current Price (High to Low)":
        filtered = sorted(filtered, key=lambda x: x["current_price"], reverse=True)
    elif sort_by == "Total Growth (Highest)":
        filtered = sorted(filtered, key=lambda x: x["total_growth"] or -1, reverse=True)

    if st.session_state.view_record:
        vr = st.session_state.view_record
        st.markdown(
            f"""
            <div class="insight-banner" style="margin-bottom:0.75rem;">
                <b>Saved {vr['analysis_type']} Details:</b> {vr['area']}, {vr['state']} ({vr['property_type']}) &bull;
                Current: <b>{fmt_naira(vr['current_price'])}</b> &bull;
                Projected: <b>{fmt_naira(vr['projected_price'])}</b> &bull;
                Tier: <b>{vr['market_tier']}</b>
            </div>
            """,
            unsafe_allow_html=True,
        )

    per_page = 5
    total_filtered = len(filtered)
    total_pages = max(1, (total_filtered + per_page - 1) // per_page)
    if st.session_state.saved_page_num > total_pages:
        st.session_state.saved_page_num = total_pages
    start_idx = (st.session_state.saved_page_num - 1) * per_page
    page_rows = filtered[start_idx : start_idx + per_page]

    st.markdown('<div class="ui-card">', unsafe_allow_html=True)
    hdr_cols = st.columns([1.0, 1.6, 1.3, 1.2, 1.25, 0.9, 0.75, 0.95, 0.85])
    headers = [
        "Analysis Type",
        "Location",
        "Property Type",
        "Current Price (₦)",
        "Projected Price (₦)",
        "Total Growth",
        "Target Year",
        "Date Saved",
        "Actions",
    ]
    for col, h_txt in zip(hdr_cols, headers):
        col.markdown(
            f"<div style='font-size:0.8rem; font-weight:700; color:#475569; padding-bottom:0.4rem; border-bottom:1px solid #E2E8F0;'>{h_txt}</div>",
            unsafe_allow_html=True,
        )

    if not page_rows:
        st.info("No saved analyses match your current filter.")
    else:
        for r in page_rows:
            rc = st.columns([1.0, 1.6, 1.3, 1.2, 1.25, 0.9, 0.75, 0.95, 0.85])
            badge_html = (
                '<span class="badge-green">📈 Forecast</span>'
                if r["analysis_type"] == "Forecast"
                else '<span class="badge-blue">🏠 Valuation</span>'
            )
            rc[0].markdown(badge_html, unsafe_allow_html=True)
            rc[1].markdown(f"<span style='font-weight:600; font-size:0.86rem;'>{r['area']}, {r['state']}</span>", unsafe_allow_html=True)
            rc[2].markdown(f"<span style='font-size:0.85rem;'>{r['property_type']}</span>", unsafe_allow_html=True)
            rc[3].markdown(f"<span style='font-size:0.85rem; font-weight:600;'>{int(r['current_price']):,}</span>", unsafe_allow_html=True)
            rc[4].markdown(
                f"<span style='font-size:0.85rem; font-weight:600;'>{int(r['projected_price']):,}</span>"
                if r["projected_price"]
                else "—",
                unsafe_allow_html=True,
            )
            rc[5].markdown(
                f"<span class='badge-green'>+{r['total_growth']:.1f}%</span>" if r["total_growth"] else "—",
                unsafe_allow_html=True,
            )
            rc[6].markdown(f"<span style='font-size:0.85rem;'>{r['target_year'] or '—'}</span>", unsafe_allow_html=True)
            rc[7].markdown(f"<span style='font-size:0.83rem; color:#475569;'>{r['date_saved']}</span>", unsafe_allow_html=True)

            act1, act2 = rc[8].columns(2)
            if act1.button("👁️", key=f"view_{r['id']}", help="View details"):
                st.session_state.view_record = r
                st.rerun()
            if act2.button("🗑️", key=f"del_{r['id']}", help="Delete record"):
                delete_saved_analysis(r["id"])
                if st.session_state.view_record and st.session_state.view_record["id"] == r["id"]:
                    st.session_state.view_record = None
                st.rerun()

    p_left, p_right = st.columns([3, 1])
    with p_left:
        end_idx = min(start_idx + per_page, total_filtered)
        shown_from = start_idx + 1 if total_filtered > 0 else 0
        st.caption(f"Showing {shown_from} – {end_idx} of {total_filtered} analyses")
    with p_right:
        pg1, pg2 = st.columns(2)
        if pg1.button("◀ Prev", disabled=st.session_state.saved_page_num <= 1, key="pg_prev"):
            st.session_state.saved_page_num -= 1
            st.rerun()
        if pg2.button("Next ▶", disabled=st.session_state.saved_page_num >= total_pages, key="pg_next"):
            st.session_state.saved_page_num += 1
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)


# =========================================================
# 8. RESTRICTED ADMIN SECTION (Hidden from normal users)
# =========================================================
elif st.session_state.active_page == "Admin":
    if not st.session_state.admin_unlocked:
        st.error("Restricted administrative section.")
    else:
        st.markdown('<div class="page-title">Operator &amp; Model Administration</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="page-subtitle">Restricted controls for model retraining and baseline market overrides.</div>',
            unsafe_allow_html=True,
        )

        a1, a2 = st.columns(2)
        with a1:
            st.markdown('<div class="ui-card"><div style="font-size:1.05rem; font-weight:700; margin-bottom:0.6rem;">Retrain Valuation Model</div>', unsafe_allow_html=True)
            if st.button("Run Nationwide Model Retraining", type="primary", key="retrain_btn"):
                stats = train_valuation_model()
                st.success(
                    f"Model trained across {stats['states_covered']} states ({stats['samples_trained']} profiles, R² = {stats['r2_score']})."
                )
            st.markdown("</div>", unsafe_allow_html=True)

        with a2:
            st.markdown('<div class="ui-card"><div style="font-size:1.05rem; font-weight:700; margin-bottom:0.6rem;">Location Baseline Override</div>', unsafe_allow_html=True)
            ov_s = st.selectbox("State / FCT", get_states(), key="ov_state")
            ov_a = st.selectbox("Area / Community", get_areas_for_state(ov_s), key="ov_area")
            cur_m = get_location_metrics(ov_s, ov_a)
            ov_p = st.number_input("Base Price (₦)", min_value=5_000_000.0, value=float(cur_m["estimated_price"]), step=5_000_000.0)
            ov_c = st.number_input("Annual Growth Rate (%)", min_value=1.0, max_value=25.0, value=round(cur_m["cagr"] * 100, 1), step=0.1)
            if st.button("Save Location Override", type="primary", key="save_ov_btn"):
                upsert_market_override(ov_s, ov_a, ov_p, ov_c / 100.0)
                st.success(f"Updated baseline for {ov_a}, {ov_s}.")
            st.markdown("</div>", unsafe_allow_html=True)
"""
MandiMitra AI - Reusable UI Components & Plotly Chart Builders
--------------------------------------------------------------
Centralizes styling (green, white, and subtle earthy tones), KPI cards,
banners, input forms, formatted tables, and interactive Plotly charts so
`app.py` stays clean, modular, and easy to maintain.
"""

from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from profit import TRANSPORT_MODES, format_inr, format_kg
from translations import crop_label, t

# Earthy agri-tech palette
COLOR_PRIMARY_DARK = "#1B5E20"
COLOR_PRIMARY = "#2E7D32"
COLOR_PRIMARY_LIGHT = "#66BB6A"
COLOR_EARTH = "#8D6E63"
COLOR_AMBER = "#D97706"
COLOR_RED = "#DC2626"
COLOR_BLUE = "#0284C7"
COLOR_SLATE = "#64748B"

SELLING_REQUIREMENT_OPTIONS = [
    "Maximize estimated net profit",
    "Need immediate sale today",
    "Can hold produce 1-2 days for better returns",
    "Prefer lowest spoilage / safest handling",
    "Minimize upfront transport and market expenses",
]

CROP_WASTE_TIPS: Dict[str, List[str]] = {
    "Tomato": [
        "Use rigid ventilated plastic crates instead of tightly packed sacks to prevent crushing.",
        "Separate ripe, firm, and damaged tomatoes before loading so bruising does not spread.",
        "Transport during early morning or evening to reduce heat-related softening.",
        "Avoid direct sunlight exposure while waiting at the market yard.",
    ],
    "Rice": [
        "Dry paddy/rice to safe storage moisture levels before bagging to avoid mold growth.",
        "Use clean, dry jute or woven bags stacked on wooden pallets off damp floors.",
        "Check bags regularly for moisture seepage and pest activity during storage.",
        "Keep loading/unloading areas covered during sudden rain.",
    ],
    "Onion": [
        "Cure harvested onions thoroughly in shade with good airflow before packing.",
        "Pack in breathable mesh bags rather than airtight plastic sacks.",
        "Discard sprouted, bruised, or rotting bulbs early to protect the rest of the lot.",
        "Store in cool, dry, well-ventilated spaces away from floor dampness.",
    ],
    "Potato": [
        "Handle gently during digging and loading to minimize skin scuffs and cuts.",
        "Keep tubers shielded from direct light to prevent greening.",
        "Remove cut or diseased potatoes before placing bags in transit or storage.",
        "Ensure ventilation in transit bags to prevent moisture buildup and rot.",
    ],
    "Wheat": [
        "Keep grain clean, dry, and properly sealed against humidity and moisture.",
        "Elevate grain sacks on pallets or tarpaulins rather than bare concrete or soil.",
        "Use tarpaulin covers on open transport vehicles to protect against rain and dust.",
        "Monitor stored grain periodically for insects and moisture pockets.",
    ],
    "Chilli": [
        "Ensure dry chillies are evenly dried before packing to avoid discoloration or fungal spots.",
        "Keep sacks completely protected from moisture and sudden rain during transport.",
        "Grade by color and quality before dispatch to avoid unnecessary re-handling at the mandi.",
        "Store away from damp walls with steady airflow.",
    ],
    "Cotton": [
        "Keep cotton clean and free from foreign fibers, leaves, and moisture.",
        "Cover bales/heaps securely during transport to prevent wind loss and rain damage.",
        "Separate wet or stained lots from clean dry lots before weighing.",
        "Store on dry raised surfaces to prevent dampness at the bottom layer.",
    ],
}

CUSTOM_CSS = """
<style>
    /* Main canvas — soft earthy off-white */
    .stApp {
        background-color: #F6F9F4;
        color: #1E293B;
    }
    footer {visibility: hidden;}

    /* Sidebar — deep forest green with crisp contrast */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #143618 0%, #1B5E20 55%, #256B2A 100%);
        color: #F8FAFC;
    }
    section[data-testid="stSidebar"] * {
        color: #F1F8F2;
    }
    section[data-testid="stSidebar"] .stRadio label {
        background: rgba(255, 255, 255, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 9px;
        padding: 0.36rem 0.65rem;
        margin-bottom: 0.18rem;
        font-size: 0.89rem;
        transition: all 0.15s ease;
    }
    section[data-testid="stSidebar"] .stRadio label:hover {
        background: rgba(255, 255, 255, 0.15);
        border-color: rgba(165, 214, 167, 0.65);
    }

    /* Hero banner */
    .hero-card {
        background: linear-gradient(135deg, #1B5E20 0%, #2E7D32 58%, #4C8C4A 100%);
        color: #FFFFFF;
        padding: 1.55rem 1.85rem;
        border-radius: 18px;
        margin-bottom: 1rem;
        border-bottom: 4px solid #8D6E63;
        box-shadow: 0 8px 24px rgba(27, 94, 32, 0.16);
    }
    .hero-tag {
        display: inline-block;
        background: rgba(255, 255, 255, 0.18);
        border: 1px solid rgba(255, 255, 255, 0.30);
        padding: 0.2rem 0.72rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        margin-bottom: 0.45rem;
    }
    .hero-title {
        font-size: 2rem;
        font-weight: 800;
        margin: 0;
        line-height: 1.15;
    }
    .hero-subtitle {
        font-size: 1rem;
        opacity: 0.94;
        margin-top: 0.4rem;
        margin-bottom: 0;
    }

    /* Banners */
    .demo-banner {
        background-color: #FFFBEB;
        border: 1px solid #F59E0B;
        border-left: 5px solid #B45309;
        color: #78350F;
        padding: 0.7rem 1rem;
        border-radius: 10px;
        font-size: 0.87rem;
        margin-bottom: 1rem;
    }
    .info-earthy {
        background-color: #F5F1EC;
        border: 1px solid #D7CCC8;
        border-left: 5px solid #8D6E63;
        color: #3E2723;
        padding: 0.75rem 1rem;
        border-radius: 10px;
        font-size: 0.88rem;
        margin-bottom: 0.9rem;
    }

    /* KPI metric cards */
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #D8E8D9;
        border-top: 4px solid #2E7D32;
        border-radius: 14px;
        padding: 0.95rem 1.1rem;
        box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
        height: 100%;
    }
    .kpi-card.accent {
        border-top-color: #1B5E20;
        background: linear-gradient(180deg, #EEF9EF 0%, #FFFFFF 100%);
    }
    .kpi-card.warn {
        border-top-color: #D97706;
        background: linear-gradient(180deg, #FFFDF5 0%, #FFFFFF 100%);
    }
    .kpi-card.danger {
        border-top-color: #DC2626;
        background: linear-gradient(180deg, #FEF2F2 0%, #FFFFFF 100%);
    }
    .kpi-card.earth {
        border-top-color: #8D6E63;
        background: linear-gradient(180deg, #FAF6F3 0%, #FFFFFF 100%);
    }
    .kpi-label {
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #475569;
        margin-bottom: 0.3rem;
    }
    .kpi-value {
        font-size: 1.38rem;
        font-weight: 800;
        color: #143618;
        line-height: 1.2;
        word-break: break-word;
    }
    .kpi-sub {
        font-size: 0.79rem;
        color: #64748B;
        margin-top: 0.28rem;
    }

    /* Spotlight card */
    .spotlight-card {
        background: linear-gradient(135deg, #E8F5E9 0%, #FFFFFF 100%);
        border: 1.5px solid #4CAF50;
        border-radius: 16px;
        padding: 1.25rem 1.45rem;
        margin-bottom: 1rem;
    }
    .spotlight-badge {
        display: inline-block;
        background: #1B5E20;
        color: #FFFFFF;
        font-size: 0.71rem;
        font-weight: 700;
        padding: 0.18rem 0.65rem;
        border-radius: 999px;
        letter-spacing: 0.04em;
        margin-bottom: 0.42rem;
    }
    .urgency-banner {
        border-radius: 14px;
        padding: 1rem 1.25rem;
        margin-bottom: 1rem;
        color: #FFFFFF;
    }
    .insight-callout {
        background: #ECFDF5;
        border: 1px solid #6EE7B7;
        border-left: 5px solid #059669;
        border-radius: 10px;
        padding: 0.85rem 1.05rem;
        color: #064E3B;
        margin: 0.75rem 0 1rem 0;
        font-size: 0.91rem;
    }
    .formula-step {
        background: #F8FBF8;
        border: 1px solid #DCEADC;
        border-radius: 10px;
        padding: 0.68rem 0.95rem;
        margin-bottom: 0.52rem;
    }
    .sidebar-pill {
        background: rgba(255, 255, 255, 0.12);
        border: 1px solid rgba(255, 255, 255, 0.22);
        border-radius: 10px;
        padding: 0.6rem 0.78rem;
        font-size: 0.79rem;
        margin-top: 0.5rem;
    }
    .stButton > button {
        border-radius: 10px;
        font-weight: 600;
    }
</style>
"""


def inject_css() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_hero(subtitle: str | None = None, tag: str = "🌾 AI-POWERED AGRICULTURAL DECISION SUPPORT PLATFORM", title: str = "MandiMitra AI") -> None:
    sub = subtitle or "Sell Smart, Not Fast.  •  AI for Agriculture and Sustainability"
    st.markdown(
        f"""
        <div class="hero-card">
            <div class="hero-tag">{tag}</div>
            <h1 class="hero-title">{title}</h1>
            <p class="hero-subtitle">{sub}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_demo_banner(custom_text: str | None = None) -> None:
    text = custom_text or (
        "<strong>⚠️ Simulated Demonstration Data:</strong> Prices, transport, handling, storage costs "
        "(per 100 kg baseline, scaled linearly with quantity), and spoilage percentages in "
        "<code>market_data.csv</code> are <strong>simulated demo values — NOT live mandi prices</strong>. "
        "Always verify actual local market rates before transporting your crop."
    )
    st.markdown(f'<div class="demo-banner">{text}</div>', unsafe_allow_html=True)


def render_earthy_note(html_text: str) -> None:
    st.markdown(f'<div class="info-earthy">{html_text}</div>', unsafe_allow_html=True)


def render_kpi_card(label: str, value: str, subtext: str = "", variant: str = "") -> None:
    cls = f"kpi-card {variant}".strip()
    st.markdown(
        f"""
        <div class="{cls}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{subtext}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_farmer_inputs(crops: List[str], key_prefix: str = "home", lang: str = "English") -> None:
    """Render shared farmer input form synced with canonical session_state keys & active language."""
    col1, col2, col3 = st.columns(3)

    with col1:
        farmer_name = st.text_input(
            t("farmer_name_opt", lang),
            value=st.session_state["farmer_name"],
            placeholder="e.g., Ramesh Kumar",
            key=f"{key_prefix}_farmer_name",
        )
        location = st.text_input(
            t("district_opt", lang),
            value=st.session_state["location"],
            placeholder="e.g., Tenali, Guntur",
            key=f"{key_prefix}_location",
        )

    with col2:
        crop_index = crops.index(st.session_state["crop"]) if st.session_state["crop"] in crops else 0
        crop = st.selectbox(
            t("crop_label", lang),
            options=crops,
            format_func=lambda c: crop_label(c, lang),
            index=crop_index,
            key=f"{key_prefix}_crop",
        )
        quantity_kg = st.number_input(
            t("quantity_label", lang),
            min_value=1.0,
            max_value=10_000_000.0,
            value=float(st.session_state["quantity_kg"]),
            step=50.0,
            help="Costs from the dataset (per 100 kg) scale linearly with this quantity.",
            key=f"{key_prefix}_quantity",
        )

    with col3:
        req_idx = (
            SELLING_REQUIREMENT_OPTIONS.index(st.session_state["selling_requirements"])
            if st.session_state["selling_requirements"] in SELLING_REQUIREMENT_OPTIONS
            else 0
        )
        selling_req = st.selectbox(
            t("selling_req_label", lang),
            options=SELLING_REQUIREMENT_OPTIONS,
            index=req_idx,
            key=f"{key_prefix}_req",
        )
        t_modes = list(TRANSPORT_MODES.keys())
        t_idx = (
            t_modes.index(st.session_state["transport_mode"])
            if st.session_state["transport_mode"] in t_modes
            else 0
        )
        transport_mode = st.selectbox(
            t("transport_pref_label", lang),
            options=t_modes,
            index=t_idx,
            help="Choose a simulated transport preset or enter your own transport cost.",
            key=f"{key_prefix}_tmode",
        )

    custom_val = st.session_state["custom_transport_value"]
    mode_cfg = TRANSPORT_MODES[transport_mode]
    if mode_cfg["mode"] == "per_kg":
        custom_val = st.number_input(
            t("custom_t_pkg", lang),
            min_value=0.0,
            max_value=500.0,
            value=float(custom_val) if custom_val <= 500 else 2.0,
            step=0.25,
            key=f"{key_prefix}_tval_pkg",
        )
    elif mode_cfg["mode"] == "flat_total":
        custom_val = st.number_input(
            t("custom_t_flat", lang),
            min_value=0.0,
            max_value=50_000_000.0,
            value=float(custom_val),
            step=100.0,
            key=f"{key_prefix}_tval_flat",
        )

    st.caption(f"🚚 {mode_cfg['description']}")

    st.session_state["farmer_name"] = farmer_name
    st.session_state["location"] = location
    st.session_state["crop"] = crop
    st.session_state["quantity_kg"] = float(quantity_kg)
    st.session_state["selling_requirements"] = selling_req
    st.session_state["transport_mode"] = transport_mode
    st.session_state["custom_transport_value"] = float(custom_val)


def make_formatted_table(results_df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Rank": results_df["rank"].apply(lambda r: f"🏆 #{r}" if r == 1 else f"#{r}"),
            "Market Name": results_df["market"],
            "Selling Price (/kg)": results_df["selling_price"].apply(format_inr),
            "Transport Cost": results_df["transport_expense"].apply(format_inr),
            "Handling Charges": results_df["handling_expense"].apply(format_inr),
            "Storage Expenses": results_df["storage_expense"].apply(format_inr),
            "Spoilage (%)": results_df["spoilage_percent"].apply(lambda v: f"{v:.1f}%"),
            "Spoiled Qty": results_df["spoiled_quantity_kg"].apply(format_kg),
            "Actual Revenue": results_df["actual_revenue"].apply(format_inr),
            "Total Expenses": results_df["total_expenses"].apply(format_inr),
            "Est. Net Profit": results_df["estimated_net_profit"].apply(format_inr),
            "Net / kg": results_df["net_per_kg"].apply(format_inr),
        }
    )


# -----------------------------------------------------------------------------
# Existing Core Charts
# -----------------------------------------------------------------------------
def build_profit_bar_chart(results_df: pd.DataFrame) -> go.Figure:
    plot_df = results_df.copy()
    plot_df["label"] = plot_df.apply(lambda r: f"#{int(r['rank'])} {r['market']}", axis=1)
    colors = [COLOR_PRIMARY_DARK if i == 0 else COLOR_PRIMARY_LIGHT if i == 1 else "#94A3B8" for i in range(len(plot_df))]

    fig = go.Figure(
        data=[
            go.Bar(
                x=plot_df["label"],
                y=plot_df["estimated_net_profit"],
                marker_color=colors,
                text=[format_inr(v, decimals=0) for v in plot_df["estimated_net_profit"]],
                textposition="outside",
                customdata=plot_df[["selling_price", "total_expenses", "spoilage_loss_inr", "net_per_kg"]].values,
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Estimated Net Profit: ₹%{y:,.2f}<br>"
                    "Selling Price: ₹%{customdata[0]:,.2f}/kg<br>"
                    "Total Expenses: ₹%{customdata[1]:,.2f}<br>"
                    "Spoilage Loss: ₹%{customdata[2]:,.2f}<br>"
                    "Net Realization: ₹%{customdata[3]:,.2f}/kg"
                    "<extra></extra>"
                ),
            )
        ]
    )
    max_val = max(float(plot_df["estimated_net_profit"].max()), 0.0)
    min_val = min(float(plot_df["estimated_net_profit"].min()), 0.0)
    fig.update_layout(
        title="Estimated Net Profit by Market (₹)",
        yaxis_title="Estimated Net Profit (₹)",
        yaxis_range=[min_val - abs(min_val) * 0.15, max_val + max(max_val * 0.16, 100)],
        template="plotly_white",
        height=405,
        margin=dict(l=20, r=20, t=55, b=20),
    )
    fig.update_yaxes(tickprefix="₹", separatethousands=True, gridcolor="#E5EFE6")
    return fig


def build_revenue_vs_expense_chart(results_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    markets = results_df["market"].tolist()
    series = [
        ("Actual Revenue", results_df["actual_revenue"], COLOR_PRIMARY),
        ("Total Expenses", results_df["total_expenses"], COLOR_AMBER),
        ("Spoilage Loss", results_df["spoilage_loss_inr"], COLOR_RED),
        ("Estimated Net Profit", results_df["estimated_net_profit"], COLOR_BLUE),
    ]
    for name, values, color in series:
        fig.add_trace(
            go.Bar(
                name=name,
                x=markets,
                y=values,
                marker_color=color,
                hovertemplate=f"<b>%{{x}}</b><br>{name}: ₹%{{y:,.2f}}<extra></extra>",
            )
        )
    fig.update_layout(
        title="Revenue vs Expenses, Spoilage Loss & Net Profit (₹)",
        barmode="group",
        yaxis_title="Amount (₹)",
        template="plotly_white",
        height=425,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=70, b=20),
    )
    fig.update_yaxes(tickprefix="₹", separatethousands=True, gridcolor="#E5EFE6")
    return fig


def build_price_vs_net_chart(results_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    markets = results_df["market"].tolist()
    fig.add_trace(
        go.Bar(
            name="Headline Selling Price (₹/kg)",
            x=markets,
            y=results_df["selling_price"],
            marker_color="#86EFAC",
            text=[f"₹{v:,.2f}" for v in results_df["selling_price"]],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Selling Price: ₹%{y:,.2f}/kg<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Net Realization After Costs & Spoilage (₹/kg)",
            x=markets,
            y=results_df["net_per_kg"],
            marker_color=COLOR_PRIMARY_DARK,
            text=[f"₹{v:,.2f}" for v in results_df["net_per_kg"]],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Net Realization: ₹%{y:,.2f}/kg<extra></extra>",
        )
    )
    max_y = max(float(results_df["selling_price"].max()), float(results_df["net_per_kg"].max()), 1.0)
    fig.update_layout(
        title="Why Selling Price Alone Misleads: Headline Price vs Net Realization (₹/kg)",
        barmode="group",
        yaxis_title="₹ per kg",
        yaxis_range=[min(0.0, float(results_df["net_per_kg"].min()) * 1.2), max_y * 1.22],
        template="plotly_white",
        height=390,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=70, b=20),
    )
    fig.update_yaxes(tickprefix="₹", gridcolor="#E5EFE6")
    return fig


def build_expense_donut(row: pd.Series) -> go.Figure:
    fig = go.Figure(
        data=[
            go.Pie(
                labels=["Transportation", "Handling", "Storage", "Spoilage Loss"],
                values=[
                    float(row["transport_expense"]),
                    float(row["handling_expense"]),
                    float(row["storage_expense"]),
                    float(row["spoilage_loss_inr"]),
                ],
                hole=0.52,
                marker_colors=[COLOR_PRIMARY, COLOR_PRIMARY_LIGHT, COLOR_BLUE, COLOR_RED],
                textinfo="label+percent",
                hovertemplate="<b>%{label}</b><br>₹%{value:,.2f} (%{percent})<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        title=f"Value Lost to Costs & Spoilage — {row['market']}",
        template="plotly_white",
        height=345,
        margin=dict(l=10, r=10, t=55, b=10),
        showlegend=False,
    )
    return fig


def build_spoilage_chart(results_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    markets = results_df["market"].tolist()
    fig.add_trace(
        go.Bar(
            name="Saleable Quantity (kg)",
            x=markets,
            y=results_df["saleable_quantity_kg"],
            marker_color=COLOR_PRIMARY,
            hovertemplate="<b>%{x}</b><br>Saleable: %{y:,.1f} kg<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Estimated Spoiled Quantity (kg)",
            x=markets,
            y=results_df["spoiled_quantity_kg"],
            marker_color=COLOR_RED,
            hovertemplate="<b>%{x}</b><br>Spoiled: %{y:,.1f} kg<extra></extra>",
        )
    )
    fig.update_layout(
        title="Saleable vs Potentially Spoiled Quantity (kg)",
        barmode="stack",
        yaxis_title="Quantity (kg)",
        template="plotly_white",
        height=385,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=65, b=20),
    )
    fig.update_yaxes(gridcolor="#E5EFE6")
    return fig


# -----------------------------------------------------------------------------
# New Charts for Features 1, 3, and 4
# -----------------------------------------------------------------------------
def build_simulator_comparison_chart(sim_result: Dict[str, Any]) -> go.Figure:
    """Grouped bar chart comparing Original vs Simulated financial metrics."""
    orig = sim_result["original"]
    sim = sim_result["simulated"]
    categories = ["Actual Revenue", "Total Expenses", "Spoilage Loss", "Est. Net Profit"]
    orig_vals = [
        orig["actual_revenue"],
        orig["total_expenses"],
        orig["spoilage_loss_inr"],
        orig["estimated_net_profit"],
    ]
    sim_vals = [
        sim["actual_revenue"],
        sim["total_expenses"],
        sim["spoilage_loss_inr"],
        sim["estimated_net_profit"],
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Original Baseline",
            x=categories,
            y=orig_vals,
            marker_color=COLOR_EARTH,
            text=[format_inr(v, 0) for v in orig_vals],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Original: ₹%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Simulated Scenario",
            x=categories,
            y=sim_vals,
            marker_color=COLOR_PRIMARY_DARK,
            text=[format_inr(v, 0) for v in sim_vals],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Simulated: ₹%{y:,.2f}<extra></extra>",
        )
    )
    max_y = max(max(orig_vals), max(sim_vals), 100)
    min_y = min(min(orig_vals), min(sim_vals), 0)
    fig.update_layout(
        title=f"Original vs Simulated — {sim_result['market']} ({sim_result['crop']})",
        barmode="group",
        yaxis_title="Amount (₹)",
        yaxis_range=[min_y - abs(min_y) * 0.2, max_y * 1.2],
        template="plotly_white",
        height=405,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=70, b=20),
    )
    fig.update_yaxes(tickprefix="₹", separatethousands=True, gridcolor="#E5EFE6")
    return fig


def build_negotiation_price_chart(neg_result: Dict[str, Any]) -> go.Figure:
    """Compare Break-Even Price vs Buyer's Offer vs Target Selling Price (₹/kg)."""
    labels = ["Break-Even Price", "Buyer's Offer", "Target Selling Price"]
    values = [
        neg_result["break_even_price"],
        neg_result["buyer_offer_price"],
        neg_result["target_selling_price"],
    ]
    offer_color = (
        COLOR_PRIMARY_DARK
        if neg_result["verdict_code"] == "MEETS_TARGET"
        else COLOR_AMBER
        if neg_result["verdict_code"] == "BELOW_TARGET"
        else COLOR_RED
    )
    colors = [COLOR_SLATE, offer_color, COLOR_PRIMARY]

    fig = go.Figure(
        data=[
            go.Bar(
                x=labels,
                y=values,
                marker_color=colors,
                text=[format_inr(v, 2) for v in values],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>₹%{y:,.2f} / kg<extra></extra>",
            )
        ]
    )
    max_y = max(max(values), 1.0)
    fig.update_layout(
        title=f"Price Benchmark per kg — {neg_result['crop']}",
        yaxis_title="Price per kg (₹/kg)",
        yaxis_range=[0, max_y * 1.25],
        template="plotly_white",
        height=370,
        margin=dict(l=20, r=20, t=55, b=20),
    )
    fig.update_yaxes(tickprefix="₹", gridcolor="#E5EFE6")
    return fig


def build_shared_truck_farmer_chart(opt_result: Dict[str, Any]) -> go.Figure:
    """Grouped bar chart comparing individual vs allocated shared transport cost per farmer."""
    allocs = opt_result["allocations"]
    names = [a["farmer_id"] for a in allocs]
    ind_costs = [a["individual_cost"] for a in allocs]
    shared_costs = [a["allocated_shared_cost"] for a in allocs]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Individual Transport Cost",
            x=names,
            y=ind_costs,
            marker_color=COLOR_EARTH,
            text=[format_inr(v, 0) for v in ind_costs],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Individual: ₹%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Allocated Shared Cost",
            x=names,
            y=shared_costs,
            marker_color=COLOR_PRIMARY_DARK,
            text=[format_inr(v, 0) for v in shared_costs],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Shared Share: ₹%{y:,.2f}<extra></extra>",
        )
    )
    max_y = max(max(ind_costs, default=100), max(shared_costs, default=100), 100)
    fig.update_layout(
        title="Transport Cost per Farmer: Individual vs Shared Pool (₹)",
        barmode="group",
        yaxis_title="Transport Cost (₹)",
        yaxis_range=[0, max_y * 1.22],
        template="plotly_white",
        height=390,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=70, b=20),
    )
    fig.update_yaxes(tickprefix="₹", separatethousands=True, gridcolor="#E5EFE6")
    return fig


def build_shared_truck_total_chart(opt_result: Dict[str, Any]) -> go.Figure:
    """Summary bar chart comparing Combined Individual vs Shared Vehicle vs Savings."""
    savings = opt_result["combined_savings"]
    shared_val = opt_result.get("shared_vehicle_cost", opt_result.get("shared_total_cost", 0.0))
    labels = ["Combined Individual Cost", "Shared Vehicle Cost", "Combined Savings"]
    values = [
        opt_result["total_individual_cost"],
        shared_val,
        savings,
    ]
    colors = [COLOR_EARTH, COLOR_PRIMARY, COLOR_PRIMARY_DARK if savings >= 0 else COLOR_RED]

    fig = go.Figure(
        data=[
            go.Bar(
                x=labels,
                y=values,
                marker_color=colors,
                text=[format_inr(v, 0, show_sign=(i == 2)) for i, v in enumerate(values)],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>₹%{y:,.2f}<extra></extra>",
            )
        ]
    )
    max_y = max(max(values), 100)
    min_y = min(min(values), 0)
    fig.update_layout(
        title="Total Pooling Impact (₹)",
        yaxis_title="Amount (₹)",
        yaxis_range=[min_y - abs(min_y) * 0.25, max_y * 1.24],
        template="plotly_white",
        height=390,
        margin=dict(l=20, r=20, t=55, b=20),
    )
    fig.update_yaxes(tickprefix="₹", separatethousands=True, gridcolor="#E5EFE6")
    return fig


def render_nearby_markets_map(nearby_df: pd.DataFrame, farmer_lat: float, farmer_lon: float, farmer_label: str = "Your Location") -> None:
    """Render an interactive PyDeck map showing farmer location & nearby markets."""
    try:
        import pydeck as pdk
    except ImportError:
        st.info("Install `pydeck` to view the interactive map.")
        return

    points: List[Dict[str, Any]] = [
        {
            "name": farmer_label,
            "lat": float(farmer_lat),
            "lon": float(farmer_lon),
            "color": [2, 132, 199, 230],
            "radius": 2400,
            "tooltip": f"📍 {farmer_label}",
        }
    ]
    for i, r in nearby_df.iterrows():
        is_best = i == 0
        points.append(
            {
                "name": str(r["market"]),
                "lat": float(r["latitude"]),
                "lon": float(r["longitude"]),
                "color": [27, 94, 32, 240] if is_best else [102, 187, 106, 220],
                "radius": 2900 if is_best else 2100,
                "tooltip": f"🏪 {r['market']} | {r['distance_km']} km | Net Profit: {format_inr(r['estimated_net_profit'], 0)}",
            }
        )

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=points,
        get_position="[lon, lat]",
        get_color="color",
        get_radius="radius",
        pickable=True,
    )
    view_state = pdk.ViewState(
        latitude=float(farmer_lat),
        longitude=float(farmer_lon),
        zoom=9.2,
        pitch=0,
    )
    deck = pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        tooltip={"text": "{tooltip}"},
        map_style=None,
    )
    st.pydeck_chart(deck, width="stretch")


def render_browser_geolocation_button(button_label: str = "📍 Detect My Browser Location (GPS)") -> None:
    """
    Lightweight client-side HTML5 geolocation helper (no API keys!).
    Displays detected latitude/longitude so the farmer can copy/apply them,
    and gracefully explains permission denial or unsupported browsers.
    """
    import streamlit.components.v1 as components

    html = f"""
    <div style="font-family: system-ui, sans-serif; padding: 6px 0;">
      <button id="geoBtn" style="
        background:#1B5E20; color:white; border:none; border-radius:10px;
        padding:10px 16px; font-weight:600; font-size:14px; cursor:pointer;">
        {button_label}
      </button>
      <div id="geoOut" style="margin-top:8px; font-size:13px; color:#334155;"></div>
    </div>
    <script>
      const btn = document.getElementById('geoBtn');
      const out = document.getElementById('geoOut');
      btn.addEventListener('click', () => {{
        if (!navigator.geolocation) {{
          out.innerHTML = '⚠️ Browser geolocation is not supported here. Please use the manual Village / District fields below.';
          return;
        }}
        out.innerHTML = 'Requesting location permission from browser...';
        navigator.geolocation.getCurrentPosition(
          (pos) => {{
            const lat = pos.coords.latitude.toFixed(5);
            const lon = pos.coords.longitude.toFixed(5);
            out.innerHTML = '✅ <b>Detected GPS:</b> Latitude <code>' + lat + '</code>, Longitude <code>' + lon + '</code> — enter these values below to apply (or use manual town/district).';
          }},
          (err) => {{
            out.innerHTML = '⚠️ Location permission denied or unavailable (' + err.message + '). Please use manual Village / District entry below.';
          }},
          {{ timeout: 8000 }}
        );
      }});
    </script>
    """
    components.html(html, height=90)

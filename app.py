from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from src.analytics import compute_unit_economics, load_data, run_ab_test
from src.forecasting import day_order_halo_effect, forecast_night_demand

st.set_page_config(
    page_title="Zippto Night Owl — Decision Cockpit",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- HIGH-CONTRAST BENTO DARK THEME (SLATE + AMBER + EMERALD + CORAL) ---
st.markdown(
    """
    <style>
    .stApp {
        background: radial-gradient(circle at top left, #131c2b 0%, #090d16 60%);
        color: #f1f5f9;
    }
    .top-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 14px 22px;
        border-radius: 16px;
        background: rgba(18, 27, 43, 0.95);
        border: 1px solid rgba(148, 163, 184, 0.22);
        margin-bottom: 14px;
    }
    .top-title {
        font-size: 1.5rem;
        font-weight: 800;
        color: #f8fafc;
        margin: 0;
    }
    .pill-tag {
        display: inline-block;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 700;
        background: rgba(245, 158, 11, 0.18);
        color: #fcd34d;
        border: 1px solid rgba(245, 158, 11, 0.45);
        white-space: nowrap;
    }

    /* Labels above selectboxes & inputs */
    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] label,
    .stSelectbox label,
    .stNumberInput label,
    .stTextInput label {
        color: #e2e8f0 !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
    }

    /* Selectbox closed control */
    div[data-baseweb="select"] > div {
        background-color: #162033 !important;
        color: #f8fafc !important;
        border: 1px solid rgba(148, 163, 184, 0.35) !important;
        border-radius: 10px !important;
    }
    div[data-baseweb="select"] span {
        color: #f8fafc !important;
    }

    /* Dropdown popover menu */
    ul[role="listbox"] {
        background-color: #162033 !important;
        color: #f8fafc !important;
    }
    ul[role="listbox"] li {
        color: #f8fafc !important;
    }
    ul[role="listbox"] li:hover {
        background-color: #25344f !important;
    }

    /* Export / download button */
    [data-testid="stDownloadButton"] button,
    .stButton button {
        background: linear-gradient(135deg, #38bdf8 0%, #0284c7 100%) !important;
        color: #06101c !important;
        font-weight: 700 !important;
        border: none !important;
        border-radius: 10px !important;
    }
    [data-testid="stDownloadButton"] button:hover,
    .stButton button:hover {
        filter: brightness(1.08);
    }

    /* Expander header */
    [data-testid="stExpander"] summary {
        color: #f1f5f9 !important;
        background-color: #111927 !important;
        border: 1px solid rgba(148, 163, 184, 0.2) !important;
        border-radius: 12px !important;
    }

    /* Tabs */
    button[data-baseweb="tab"] {
        color: #cbd5e1 !important;
        font-weight: 600 !important;
        font-size: 0.95rem !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #ffffff !important;
    }

    /* Bento KPI strip */
    .bento-kpi {
        background: #111927;
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-top: 3px solid #38bdf8;
        border-radius: 14px;
        padding: 12px 14px;
        min-width: 0;
    }
    .bento-kpi.warn {
        border-top-color: #fb7185;
    }
    .bento-kpi.good {
        border-top-color: #34d399;
    }
    .bento-label {
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #cbd5e1;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .bento-num {
        font-size: clamp(1.1rem, 1.45vw, 1.5rem);
        font-weight: 750;
        color: #ffffff;
        margin-top: 4px;
        white-space: nowrap;
    }
    .bento-box {
        background: #111927;
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 16px;
        padding: 16px 18px;
        margin-top: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

TEMPLATE = "plotly_dark"
PALETTE = ["#38bdf8", "#f59e0b", "#34d399", "#fb7185"]


def style_fig(fig, title_color="#f8fafc"):
    fig.update_layout(
        paper_bgcolor="#111927",
        plot_bgcolor="#111927",
        font=dict(color="#e2e8f0"),
        title=dict(font=dict(color=title_color, size=16)),
        legend=dict(font=dict(color="#e2e8f0")),
        xaxis=dict(title_font=dict(color="#cbd5e1"), tickfont=dict(color="#cbd5e1")),
        yaxis=dict(title_font=dict(color="#cbd5e1"), tickfont=dict(color="#cbd5e1")),
        margin=dict(l=16, r=16, t=48, b=16),
    )
    return fig


@st.cache_data
def load_prepared():
    raw_df, audit = load_data()
    df = compute_unit_economics(raw_df)
    df["week_start_str"] = df["week_start"].astype(str) if "week_start" in df.columns else "All"
    return df, audit


try:
    df, audit = load_prepared()
except FileNotFoundError:
    st.error("Run `python src/data_pipeline.py` first to generate `data/processed/orders_clean.csv`.")
    st.stop()

# Header
st.markdown(
    """
    <div class="top-bar">
        <div>
            <div class="top-title">🌙 Zippto Night Owl — CFO vs. Growth Cockpit</div>
            <div style="color:#cbd5e1;font-size:0.88rem;">00:00–04:00 IST window · Launch ≥ 28 Sep 2026 · Cleaned delivered orders</div>
        </div>
        <span class="pill-tag">India AI Open · Round 2</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# Optional store-night cost override (M2 / Q6)
with st.expander("Store-night cost assumptions (Q6 / Q7)", expanded=False):
    sc1, sc2, sc3 = st.columns(3)
    night_stores = sc1.number_input("Night-enabled stores", min_value=0, value=0, step=1)
    store_nights = sc2.number_input("Store-nights since launch", min_value=0, value=0, step=1)
    unit_cost = sc3.number_input("Cost per store-night (INR)", min_value=0.0, value=2300.0, step=100.0)
    if night_stores > 0 and store_nights > 0:
        df = compute_unit_economics(
            df,
            night_store_cost=float(unit_cost),
            night_store_nights=int(night_stores * store_nights),
        )

# Balanced filter strip
f1, f2, f3, f4, f5 = st.columns([1.15, 1.15, 1.15, 1.25, 1.15])
sel_city = f1.selectbox("City", ["All"] + sorted(df["city_clean"].dropna().unique().tolist()))
sel_band = f2.selectbox("Window", ["All", "Night (00-04 IST)", "Day (04-24 IST)"])
sel_week = f3.selectbox(
    "Week",
    ["All"] + sorted(df.loc[df["since_launch"] == True, "week_start_str"].dropna().unique().tolist()),
)
group_col = next((c for c in ["experiment_group", "group", "variant", "arm"] if c in df.columns), None)
exp_vals = ["All"] + (sorted(df[group_col].dropna().astype(str).unique().tolist()) if group_col else [])
sel_exp = f4.selectbox("Experiment", exp_vals)

fdf = df[df["since_launch"] == True].copy()
if sel_city != "All":
    fdf = fdf[fdf["city_clean"] == sel_city]
if sel_band != "All":
    fdf = fdf[fdf["time_window"] == sel_band]
if sel_week != "All":
    fdf = fdf[fdf["week_start_str"] == sel_week]
if group_col and sel_exp != "All":
    fdf = fdf[fdf[group_col].astype(str) == sel_exp]

with f5:
    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
    st.download_button(
        "Export CSV",
        data=fdf.head(5000).to_csv(index=False).encode("utf-8"),
        file_name="zippto_cockpit_slice.csv",
        mime="text/csv",
        use_container_width=True,
    )

# Bento KPI strip
cm_avg = float(fdf["contribution_margin"].mean()) if len(fdf) else 0.0
on_time_available = "on_time" in fdf.columns and len(fdf) > 0
on_time = float(fdf["on_time"].mean() * 100) if on_time_available else None
night_sub = fdf[fdf["is_night"] == True]
repeat_pct = (
    float((night_sub.groupby("customer_id").size() >= 2).mean() * 100)
    if "customer_id" in night_sub.columns and len(night_sub) > 0
    else 0.0
)

k_specs = [
    ("Orders", f"{len(fdf):,}", ""),
    ("Net GMV", f"₹{fdf['net_gmv'].sum():,.0f}", "good"),
    ("AOV", f"₹{fdf['gmv'].mean():,.0f}" if len(fdf) else "₹0", ""),
    ("CM / Order", f"₹{cm_avg:,.2f}", "warn" if cm_avg < 0 else "good"),
    ("Night Repeat", f"{repeat_pct:.1f}%", ""),
    ("On-Time %", f"{on_time:.1f}%" if on_time is not None else "N/A", "good" if (on_time or 0) >= 80 else "warn"),
]
for col, (lbl, val, tone) in zip(st.columns(6), k_specs):
    col.markdown(
        f'<div class="bento-kpi {tone}"><div class="bento-label">{lbl}</div><div class="bento-num">{val}</div></div>',
        unsafe_allow_html=True,
    )

# Top pill tabs
t_ov, t_ue, t_ab, t_q, t_qa, t_fc, t_ai = st.tabs(
    ["Verdict & Bento", "Unit Economics", "Experiment", "12 Questions", "Ask the Data", "Forecast & Halo", "Audit & AI Log"]
)

with t_ov:
    left, right = st.columns([1.3, 1])
    with left:
        st.markdown('<div class="bento-box">', unsafe_allow_html=True)
        hourly = df[df["since_launch"] == True].groupby(["hour_ist", "city_clean"]).size().reset_index(name="orders")
        fig = px.area(
            hourly,
            x="hour_ist",
            y="orders",
            color="city_clean",
            template=TEMPLATE,
            color_discrete_sequence=PALETTE,
            title="Hourly Order Volume by City (00:00–04:00 IST = Night Launch)",
        )
        fig.add_vrect(x0=0, x1=3.5, fillcolor="rgba(245,158,11,0.12)", line_width=0)
        st.plotly_chart(style_fig(fig, "#fbbf24"), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with right:
        st.markdown('<div class="bento-box">', unsafe_allow_html=True)
        city_cm = fdf.groupby("city_clean")["contribution_margin"].mean().sort_values().reset_index()
        fig2 = px.bar(
            city_cm,
            x="contribution_margin",
            y="city_clean",
            orientation="h",
            color=city_cm["contribution_margin"] < 0,
            color_discrete_map={True: "#fb7185", False: "#34d399"},
            template=TEMPLATE,
            title="Contribution Margin / Order by City",
        )
        fig2.update_layout(showlegend=False)
        st.plotly_chart(style_fig(fig2, "#38bdf8"), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

with t_ue:
    st.markdown('<div class="bento-box">', unsafe_allow_html=True)
    tbl = (
        df[df["since_launch"] == True]
        .groupby(["city_clean", "time_window"])
        .agg(
            orders=("gmv", "count"),
            net_gmv=("net_gmv", "sum"),
            aov=("gmv", "mean"),
            cm_per_order=("contribution_margin", "mean"),
        )
        .reset_index()
    )
    st.dataframe(tbl, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

with t_ab:
    st.markdown('<div class="bento-box">', unsafe_allow_html=True)
    ab = run_ab_test(df, group_col=group_col)
    if ab:
        st.write("Sample ratio:", ab["sample_ratio"])
        st.dataframe(pd.DataFrame(ab["tests"]), use_container_width=True)
        fig_ab = px.line(
            ab["weekly_trend"],
            x="week_start",
            y="night_orders_per_user",
            color=ab["group_col"],
            markers=True,
            template=TEMPLATE,
            color_discrete_sequence=PALETTE,
            title="Weekly Night Orders per Assigned User (Novelty Check)",
        )
        st.plotly_chart(style_fig(fig_ab, "#38bdf8"), use_container_width=True)
    else:
        st.info("No experiment assignment column detected.")
    st.markdown("</div>", unsafe_allow_html=True)

with t_q:
    st.markdown('<div class="bento-box">', unsafe_allow_html=True)
    launch = df[df["since_launch"] == True]
    q_rows = [
        ("Q1", "Delivered orders (16w)", f"{audit.get('clean_delivered_orders_all_16w', len(df)):,}", "SELECT COUNT(*) FROM orders_clean;"),
        ("Q2", "Net GMV by city (ranked)", str(launch.groupby("city_clean")["net_gmv"].sum().sort_values(ascending=False).round(0).to_dict()), "GROUP BY city_clean ORDER BY net_gmv DESC"),
        ("Q3", "Night share (%)", f"{launch['is_night'].mean() * 100:.2f}%", "AVG(is_night) * 100"),
        ("Q4", "AOV Night vs Day", str(launch.groupby("time_window")["gmv"].mean().round(2).to_dict()), "AVG(gmv) GROUP BY time_window"),
        ("Q5", "On-time %", str(launch.groupby("time_window")["on_time"].mean().mul(100).round(2).to_dict()) if "on_time" in launch.columns else "N/A", "AVG(delivered_mins <= promised_mins)"),
        ("Q6", "CM / order Night vs Day", str(launch.groupby("time_window")["contribution_margin"].mean().round(2).to_dict()), "cost_sheet.json formula"),
        ("Q7", "Worst night CM city", launch[launch["is_night"] == True].groupby("city_clean")["contribution_margin"].mean().idxmin() if len(launch[launch["is_night"] == True]) else "N/A", "MIN(CM) WHERE is_night = 1"),
        ("Q8", "Night repeat rate", f"{repeat_pct:.2f}%", "users with >=2 night orders / >=1"),
        ("Q9", "Refund rate (% GMV)", str(launch.groupby("time_window").apply(lambda g: g["refund"].sum() / max(g["gmv"].sum(), 1) * 100, include_groups=False).round(2).to_dict()), "SUM(refund)/SUM(gmv)*100"),
        ("Q10", "Duplicates removed", f"{audit.get('duplicate_rows_removed', 0):,}", "audit_log.json"),
        ("Q11", "Raw UTC rows", f"{audit.get('raw_utc_rows', 0):,}", "audit_log.json"),
        ("Q12", "Experiment lift", "See Experiment tab", "Welch t-test on night_orders/user"),
    ]
    st.dataframe(pd.DataFrame(q_rows, columns=["#", "Question", "Answer", "Query"]), use_container_width=True, hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)

with t_qa:
    st.markdown('<div class="bento-box">', unsafe_allow_html=True)
    prompt = st.text_input("Ask about the data (e.g., 'worst city', 'night share', 'repeat rate', 'utc')")
    if prompt:
        p = prompt.lower()
        launch = df[df["since_launch"] == True]
        if "worst" in p:
            s = launch[launch["is_night"] == True].groupby("city_clean")["contribution_margin"].mean().sort_values()
            st.success(f"Most negative night CM: **{s.index[0]}** (`₹{s.iloc[0]:.2f}`)")
        elif "share" in p:
            st.success(f"Night share: **{launch['is_night'].mean() * 100:.2f}%**")
        elif "repeat" in p:
            st.success(f"Night repeat rate: **{repeat_pct:.2f}%**")
        elif "utc" in p:
            st.success(f"Raw UTC rows: **{audit.get('raw_utc_rows', 0):,}**")
        else:
            st.info("Try: `worst city`, `night share`, `repeat rate`, or `utc`.")
    st.markdown("</div>", unsafe_allow_html=True)

with t_fc:
    st.markdown('<div class="bento-box">', unsafe_allow_html=True)
    actual, fc = forecast_night_demand(df)
    if not fc.empty:
        fig_fc = px.line(
            pd.concat([actual, fc]),
            x="week_start",
            y="night_orders",
            color="type",
            markers=True,
            template=TEMPLATE,
            color_discrete_sequence=PALETTE,
            title="4-Week Night Demand Forecast",
        )
        st.plotly_chart(style_fig(fig_fc, "#34d399"), use_container_width=True)
    halo = day_order_halo_effect(df)
    if not halo.empty:
        st.dataframe(halo, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

with t_ai:
    st.markdown('<div class="bento-box">', unsafe_allow_html=True)
    st.json(audit)
    ai_doc = Path("docs/AI_JUDGMENT.md")
    if ai_doc.exists():
        st.markdown(ai_doc.read_text(encoding="utf-8"))
    st.markdown("</div>", unsafe_allow_html=True)
import os
import streamlit as st

# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(
    page_title="MandiIQ",
    page_icon="🧅",
    layout="wide"
)

import pandas as pd
import plotly.express as px
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from scripts.llm_summary import generate_summary, risk_label, decision

# =====================================================
# DATABASE CONNECTION
# =====================================================

load_dotenv()

# Streamlit Cloud Secrets first, local .env as fallback
try:
    db_url = st.secrets.get("DB_URL") or os.getenv("DB_URL")
except Exception:
    db_url = os.getenv("DB_URL")

if not db_url:
    st.error(
        "Database URL is missing. "
        "Please configure DB_URL in Streamlit Cloud Secrets or .env."
    )
    st.stop()

try:
    engine = create_engine(
        db_url,
        pool_pre_ping=True,
        pool_recycle=1800,
        connect_args={"connect_timeout": 10}
    )

    # Test database connection
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

except SQLAlchemyError:
    st.error(
        "Unable to connect to the PostgreSQL database. "
        "Please check your database URL, credentials, server status "
        "and network access."
    )
    st.stop()

# =====================================================
# AGRICULTURE THEME
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #F6F8FC;
}

.stMarkdown, p {
    color: #222 !important;
}

h1 {
    color: #1B5E20 !important;
    font-weight: 700;
}

h2, h3 {
    color: #2E7D32 !important;
}

section[data-testid="stSidebar"] {
    background: #E8F5E9;
}

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    color: #1B5E20 !important;
}

section[data-testid="stSidebar"] label {
    color: #1B5E20 !important;
    font-weight: 700;
}

section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
    background: #FDD835 !important;
    border: 2px solid #F9A825 !important;
    border-radius: 10px !important;
}

section[data-testid="stSidebar"] div[data-baseweb="select"] span {
    color: #1B5E20 !important;
    font-weight: bold !important;
}

section[data-testid="stSidebar"] div[data-baseweb="select"] svg {
    fill: #1B5E20 !important;
}

ul[data-baseweb="menu"] {
    background: white !important;
}

ul[data-baseweb="menu"] li {
    color: #1B5E20 !important;
}

section[data-testid="stSidebar"] div[data-testid="stNumberInput"] input {
    background: #FDD835 !important;
    color: #1B5E20 !important;
    font-weight: bold !important;
    border: 2px solid #F9A825 !important;
    border-radius: 10px !important;
}

section[data-testid="stSidebar"] div[data-testid="stNumberInput"] button {
    background: #F9A825 !important;
    color: #1B5E20 !important;
}

section[data-testid="stSidebar"] div[role="radiogroup"] {
    background: #F1F8E9;
    padding: 10px;
    border-radius: 10px;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label {
    color: #1B5E20 !important;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 18px;
    border-radius: 15px;
    border: 2px solid #C8E6C9;
    box-shadow: 0px 4px 10px rgba(0,0,0,.08);
}

div[data-testid="stMetricLabel"] {
    color: #666 !important;
}

div[data-testid="stMetricValue"] {
    color: #1B5E20 !important;
    font-size: 30px;
    font-weight: bold;
}

.stButton > button {
    width: 100%;
    background: #2E7D32;
    color: white !important;
    border-radius: 10px;
    font-weight: bold;
    height: 48px;
}

.stButton > button:hover {
    background: #1B5E20;
}

[data-testid="stDataFrame"] {
    border-radius: 12px;
}

.stSlider [data-baseweb="slider"] > div > div {
    background: #C8E6C9 !important;
}

.stSlider [role="slider"] {
    background: #FDD835 !important;
    border: 3px solid #2E7D32 !important;
}

button[data-baseweb="tab"] {
    color: #1B5E20 !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    background: #FDD835 !important;
    border-radius: 8px;
}

details {
    background: white;
    border-radius: 12px;
    padding: 8px;
}

.stCaption {
    color: #4E4E4E !important;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# PAGE HEADER
# =====================================================

st.title("🧅 MandiIQ")
st.subheader("AI Powered Mandi Arbitrage Intelligence")

# =====================================================
# LOAD DATA
# =====================================================

query = """
SELECT *
FROM market_opportunity_summary
ORDER BY score DESC
"""

try:
    df = pd.read_sql(text(query), engine)

except SQLAlchemyError:
    st.error(
        "Unable to load market opportunity data. "
        "Please check whether market_opportunity_summary exists "
        "in your PostgreSQL database."
    )
    st.stop()

if df.empty:
    st.warning("No market opportunity data is currently available.")
    st.stop()

required_columns = [
    "market_from",
    "market_to",
    "avg_profit",
    "avg_transport",
    "avg_price_gap",
    "persistence_percent",
    "score",
    "days_observed",
    "profitable_days",
    "min_profit",
    "max_profit",
]

missing_columns = [
    col for col in required_columns if col not in df.columns
]

if missing_columns:
    st.error(
        f"Required database columns are missing: {missing_columns}. "
        "Re-run scripts/arbitrage_v2.py and reload "
        "market_opportunity_summary into PostgreSQL."
    )
    st.stop()

# =====================================================
# RISK (shared rules live in scripts/llm_summary.py)
# =====================================================

df["Risk"] = df["persistence_percent"].apply(risk_label)

# =====================================================
# READABLE TABLE HELPER
# =====================================================

DISPLAY_COLUMNS = {
    "market_from": "From",
    "market_to": "To",
    "days_observed": "Days observed",
    "profitable_days": "Profitable days",
    "persistence_percent": "% days profitable",
    "avg_profit": "Avg profit (₹/quintal)",
    "min_profit": "Worst day (₹/quintal)",
    "max_profit": "Best day (₹/quintal)",
    "avg_transport": "Transport (₹/quintal)",
    "Risk": "Risk",
}


def show_table(frame):
    st.dataframe(
        frame[list(DISPLAY_COLUMNS)]
        .rename(columns=DISPLAY_COLUMNS)
        .round(1),
        use_container_width=True,
        hide_index=True
    )


# =====================================================
# TRADER INPUT
# =====================================================

st.sidebar.header("🚜 Trader Input")

markets = sorted(df["market_from"].dropna().unique())

if not markets:
    st.warning("No source markets are available.")
    st.stop()

market = st.sidebar.selectbox(
    "Select Your Market",
    markets
)

quantity = st.sidebar.number_input(
    "Quantity (Quintals)",
    min_value=1,
    value=100
)

goal = st.sidebar.radio(
    "Trading Goal",
    ["Maximum Profit", "Lowest Risk"]
)

filtered = df[df["market_from"] == market].copy()

if filtered.empty:
    st.warning("No historical routes found from this market.")
    st.stop()

filtered = filtered.sort_values(
    "persistence_percent" if goal == "Lowest Risk" else "score",
    ascending=False
)

trader_best = filtered.iloc[0]

# =====================================================
# TRADER RECOMMENDATION
# =====================================================

# avg_profit is ALREADY net of transport, spoilage and other costs,
# so transport must not be subtracted again.
net_profit = trader_best["avg_profit"] * quantity
transport_cost = trader_best["avg_transport"] * quantity

trader_risk = risk_label(
    trader_best["persistence_percent"]
)

days_observed = int(trader_best["days_observed"])
profitable_days = int(trader_best["profitable_days"])

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "💰 Expected Profit / Quintal",
    f"₹{trader_best['avg_profit']:.0f}",
    help="Average over all observed days, after transport, spoilage and costs."
)

col2.metric(
    "🚚 Best Route",
    f"{trader_best['market_from']} → {trader_best['market_to']}"
)

col3.metric(
    "🎯 Worked On",
    f"{profitable_days} of {days_observed} days"
)

col4.metric(
    "⚠ Risk",
    trader_risk
)

st.success(f"""
### 📢 Today's Recommendation

**Buy From:** {trader_best['market_from']}

**Sell At:** {trader_best['market_to']}

**Quantity:** {quantity} quintals

**Transport Cost (already included in profit):** ₹{transport_cost:,.0f}

**Expected Net Profit:** ₹{net_profit:,.0f}

**Worked On:** {profitable_days} of {days_observed} days ({trader_best['persistence_percent']:.1f}%)

**Worst Day:** ₹{trader_best['min_profit'] * quantity:,.0f} | **Best Day:** ₹{trader_best['max_profit'] * quantity:,.0f}

**Risk:** {trader_risk}
""")

# =====================================================
# TRADE DECISION (same rules as the advisor below)
# =====================================================

level, message = decision(trader_best)
getattr(st, level)(message)

st.caption(
    "Based on historical price patterns. Not a forecast or a guarantee."
)

# =====================================================
# BEST OPPORTUNITIES
# =====================================================

st.subheader("🏆 Best Opportunities From Your Market")

show_table(filtered.head(5))

st.divider()

# =====================================================
# OVERALL MARKET METRICS
# =====================================================

overall_best = df.iloc[0]

col1, col2, col3 = st.columns(3)

col1.metric("Total Routes", len(df))

col2.metric(
    "Average Profit (All Routes)",
    f"₹{df['avg_profit'].mean():.2f}"
)

col3.metric(
    "Best Route (Overall)",
    f"{overall_best['market_from']} → {overall_best['market_to']}"
)

# =====================================================
# TOP TRADING ROUTES
# =====================================================

st.subheader("Top Trading Routes")

show_table(df.head(15))

# =====================================================
# CHARTS
# =====================================================

chart_labels = {
    "market_to": "Sell market",
    "avg_profit": "Avg profit (₹/quintal)",
    "persistence_percent": "% of days profitable",
    "avg_price_gap": "Avg price gap (₹/quintal)",
    "avg_transport": "Transport (₹/quintal)",
    "market_from": "Buy market",
    "score": "Score",
}

fig = px.bar(
    df.head(10),
    x="market_to",
    y="avg_profit",
    color="persistence_percent",
    hover_data=[
        "market_from",
        "avg_price_gap",
        "avg_transport"
    ],
    labels=chart_labels,
    title="Top 10 Profitable Routes"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

fig2 = px.scatter(
    df,
    x="persistence_percent",
    y="avg_profit",
    size="score",
    hover_name="market_to",
    color="score",
    labels=chart_labels,
    title="Profit vs Persistence"
)

st.plotly_chart(
    fig2,
    use_container_width=True
)

# =====================================================
# ADVISOR
# =====================================================

st.subheader("🤖 AI Trading Assistant")

if st.button("Generate Recommendation"):

    try:
        top_route = filtered.head(1)
        summary = generate_summary(top_route, df)
        st.markdown(summary)

    except Exception:
        st.warning(
            "The recommendation could not be generated. "
            "Please check the data and try again."
        )

# =====================================================
# BUSINESS INSIGHT
# =====================================================

st.subheader("📊 Quick Business Insight")

best_routes = len(df[df["avg_profit"] > 200])
safe_routes = len(df[df["persistence_percent"] > 50])

col1, col2 = st.columns(2)

with col1:
    st.info(f"""
### 💰 High Profit Routes

**{best_routes}**

routes average more than

₹200 profit per quintal.
""")

with col2:
    st.info(f"""
### 🟢 Reliable Routes

**{safe_routes}**

routes worked on more than

50% of observed days.
""")

# =====================================================
# RAW DATA
# =====================================================

with st.expander("View Complete Dataset"):
    st.dataframe(df, use_container_width=True)

# =====================================================
# FOOTER
# =====================================================

st.caption(
    "MandiIQ • AI Powered Agricultural Market Intelligence "
    "• Built using Python, PostgreSQL, Streamlit & SQL"
)

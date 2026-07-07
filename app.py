import os
import streamlit as st
import pandas as pd
import plotly.express as px
from dotenv import load_dotenv
from sqlalchemy import create_engine
from scripts.llm_summary import generate_summary

# =====================================================
# DATABASE
# =====================================================

st.markdown("""
<style>

/* =====================================
        MandiIQ Agriculture Theme
===================================== */


/* Main Background */
.stApp{
    background:#F6F8FC;
}


/* Main Text */
.stMarkdown,
p{
    color:#222 !important;
}


/* Headings */
h1{
    color:#1B5E20 !important;
    font-weight:700;
}

h2,h3{
    color:#2E7D32 !important;
}


/* =====================================
            SIDEBAR
===================================== */

section[data-testid="stSidebar"]{
    background:#E8F5E9;
}


/* Sidebar Header */
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3{
    color:#1B5E20 !important;
}


/* Sidebar Labels */
section[data-testid="stSidebar"] label{
    color:#1B5E20 !important;
    font-weight:700;
}


/* =====================================
        TRADER INPUT BOXES
===================================== */


/* Selectbox */
section[data-testid="stSidebar"] div[data-baseweb="select"] > div{

    background:#FDD835 !important;

    border:2px solid #F9A825 !important;

    border-radius:10px !important;

}


/* Selectbox Text */
section[data-testid="stSidebar"] div[data-baseweb="select"] span{

    color:#1B5E20 !important;

    font-weight:bold !important;

}


/* Dropdown Arrow */
section[data-testid="stSidebar"] div[data-baseweb="select"] svg{

    fill:#1B5E20 !important;

}



/* Dropdown Options */
ul[data-baseweb="menu"]{

    background:white !important;

}


ul[data-baseweb="menu"] li{

    color:#1B5E20 !important;

}



/* Number Input Box */

section[data-testid="stSidebar"] div[data-testid="stNumberInput"] input{

    background:#FDD835 !important;

    color:#1B5E20 !important;

    font-weight:bold !important;

    border:2px solid #F9A825 !important;

    border-radius:10px !important;

}


/* Plus Minus Buttons */

section[data-testid="stSidebar"] div[data-testid="stNumberInput"] button{

    background:#F9A825 !important;

    color:#1B5E20 !important;

}



/* =====================================
            RADIO BUTTON
===================================== */


section[data-testid="stSidebar"] div[role="radiogroup"]{

    background:#F1F8E9;

    padding:10px;

    border-radius:10px;

}


section[data-testid="stSidebar"] div[role="radiogroup"] label{

    color:#1B5E20 !important;

}



/* =====================================
            METRIC CARDS
===================================== */


div[data-testid="stMetric"]{

    background:white;

    padding:18px;

    border-radius:15px;

    border:2px solid #C8E6C9;

    box-shadow:0px 4px 10px rgba(0,0,0,.08);

}


div[data-testid="stMetricLabel"]{

    color:#666 !important;

}


div[data-testid="stMetricValue"]{

    color:#1B5E20 !important;

    font-size:30px;

    font-weight:bold;

}



/* =====================================
            BUTTON
===================================== */


.stButton>button{

    width:100%;

    background:#2E7D32;

    color:white !important;

    border-radius:10px;

    font-weight:bold;

    height:48px;

}


.stButton>button:hover{

    background:#1B5E20;

}



/* =====================================
            DATAFRAME
===================================== */


[data-testid="stDataFrame"]{

    border-radius:12px;

}



/* =====================================
            SLIDER
===================================== */


.stSlider [data-baseweb="slider"] > div > div{

    background:#C8E6C9 !important;

}


.stSlider [role="slider"]{

    background:#FDD835 !important;

    border:3px solid #2E7D32 !important;

}



/* =====================================
            TABS
===================================== */


button[data-baseweb="tab"]{

    color:#1B5E20 !important;

}


button[data-baseweb="tab"][aria-selected="true"]{

    background:#FDD835 !important;

    border-radius:8px;

}



/* =====================================
            EXPANDER
===================================== */


details{

    background:white;

    border-radius:12px;

    padding:8px;

}



/* Caption */

.stCaption{

    color:#4E4E4E !important;

}


</style>
""", unsafe_allow_html=True)
load_dotenv()
engine = create_engine(os.getenv("DB_URL"))

# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(page_title="MandiIQ", page_icon="🧅", layout="wide")
st.title("🧅 MandiIQ")
st.subheader("AI Powered Mandi Arbitrage Intelligence")

# =====================================================
# LOAD DATA
# =====================================================

query = "SELECT * FROM market_opportunity_summary ORDER BY score DESC"
df = pd.read_sql(query, engine)

def risk_label(x):
    if x > 50:
        return "🟢 Low"
    elif x > 20:
        return "🟡 Medium"
    return "🔴 High"

df["Risk"] = df["persistence_percent"].apply(risk_label)

# =====================================================
# TRADER INPUT (SIDEBAR)
# =====================================================

st.sidebar.header("🚜 Trader Input")

market = st.sidebar.selectbox("Select Your Market", sorted(df["market_from"].unique()))
quantity = st.sidebar.number_input("Quantity (Quintals)", min_value=1, value=100)
goal = st.sidebar.radio("Trading Goal", ["Maximum Profit", "Lowest Risk"])

filtered = df[df["market_from"] == market]

if filtered.empty:
    st.warning("No historical routes found from this market.")
    st.stop()

filtered = filtered.sort_values(
    "persistence_percent" if goal == "Lowest Risk" else "avg_profit",
    ascending=False
)
trader_best = filtered.iloc[0]

gross_profit = trader_best["avg_profit"] * quantity
transport_cost = trader_best["avg_transport"] * quantity
net_profit = gross_profit - transport_cost
trader_risk = risk_label(trader_best["persistence_percent"])

# =====================================================
# TRADER RECOMMENDATION
# =====================================================

col1, col2, col3, col4 = st.columns(4)
col1.metric("💰 Profit / Quintal", f"₹{trader_best['avg_profit']:.0f}")
col2.metric("🚚 Best Route", f"{trader_best['market_from']} → {trader_best['market_to']}")
col3.metric("🎯 Confidence", f"{trader_best['persistence_percent']:.1f}%")
col4.metric("⚠ Risk", trader_risk)

st.success(f"""
### 📢 Today's Recommendation

**Buy From:** {trader_best['market_from']}
**Sell At:** {trader_best['market_to']}
**Quantity:** {quantity} quintals
**Estimated Transport Cost:** ₹{transport_cost:,.0f}
**Estimated Net Profit:** ₹{net_profit:,.0f}
**Confidence:** {trader_best['persistence_percent']:.1f}%
**Risk:** {trader_risk}
""")


# =====================================================
# TRADE DECISION
# =====================================================

if trader_best["persistence_percent"] >= 50:

    st.success("🟢 Recommendation: SAFE TO TRADE TODAY")

elif trader_best["persistence_percent"] >= 20:

    st.warning("🟡 Recommendation: Trade Carefully")

else:

    st.error("🔴 Recommendation: Avoid this route today")

st.subheader("🏆 Best Opportunities From Your Market")
st.dataframe(filtered.head(5), use_container_width=True)
st.divider()

# =====================================================
# OVERALL MARKET METRICS
# =====================================================

overall_best = df.iloc[0]
col1, col2, col3 = st.columns(3)
col1.metric("Total Routes", len(df))
col2.metric("Average Profit (All Routes)", f"₹{df['avg_profit'].mean():.2f}")
col3.metric("Best Route (Overall)", f"{overall_best['market_from']} → {overall_best['market_to']}")

st.subheader("Top Trading Routes")
st.dataframe(df.head(15), use_container_width=True)

# =====================================================
# CHARTS
# =====================================================

fig = px.bar(df.head(10), x="market_to", y="avg_profit", color="persistence_percent",
             hover_data=["market_from", "avg_price_gap", "avg_transport"],
             title="Top 10 Profitable Routes")
st.plotly_chart(fig, use_container_width=True)

fig2 = px.scatter(df, x="persistence_percent", y="avg_profit", size="score",
                   hover_name="market_to", color="score", title="Profit vs Persistence")
st.plotly_chart(fig2, use_container_width=True)

# =====================================================
# AI SUMMARY
# =====================================================

# =====================================================
# AI SUMMARY
# =====================================================

st.subheader("🤖 AI Trading Assistant")

if st.button("Generate Recommendation"):

    top_route = filtered.head(1)

    st.markdown(generate_summary(top_route))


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

routes generate more than

₹200 profit per quintal.
""")

with col2:
    st.info(f"""
### 🟢 Reliable Routes

**{safe_routes}**

routes have more than

50% historical success.
""")
# =====================================================
# RAW DATA
# =====================================================

with st.expander("View Complete Dataset"):
    st.dataframe(df, use_container_width=True)

    st.divider()

st.caption(
    "MandiIQ • AI Powered Agricultural Market Intelligence • Built using Python, PostgreSQL, Streamlit & SQL"
)
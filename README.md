# 🧅 MandiIQ — AI-Powered Mandi Arbitrage Intelligence
📊 **Data source:** Government of India Agmarknet (data.gov.in)

MandiIQ is a decision-support platform that helps agricultural traders discover **profitable mandi-to-mandi trading opportunities** by considering real-world constraints like:

- 🚚 Transportation cost
- 🥬 Spoilage risk
- 📈 Historical opportunity persistence

Instead of showing simple price differences, MandiIQ identifies routes that are **consistently profitable and practically executable**.

🔗 **Live Demo:** https://mandi-iq.streamlit.app/

---

## 💡 Problem

A large price difference between two mandis does not always mean a profitable trade.

After considering logistics, spoilage, and market uncertainty:

- Many opportunities disappear
- Some are one-time price anomalies
- Traders lack reliable decision support

MandiIQ answers:

> "Which mandi routes can actually generate repeatable profit after real-world costs?"
Where OpenStreetMap could not uniquely resolve a mandi, district-level coordinates were used as a proxy

---

## 🚀 What I Built

A complete analytics pipeline that:

- Collects and cleans mandi price data
- Standardizes inconsistent market names across sources
- Calculates mandi-to-mandi price opportunities
- Adds transport cost and spoilage adjustments
- Scores routes based on profitability and persistence
- Provides interactive trader recommendations through Streamlit

---

## 📊 Key Result

Identified high-confidence trading corridors such as:

**Sangamner → Pimpalgaon**

- ✅ 64.6% historical persistence
- ✅ ₹207.74/quintal average real profit
- ✅ Profits calculated after transport and spoilage adjustments
Across 147,014 inter-mandi comparisons, only 5,163 (3.5%) remained profitable after estimated transport costs. The Lasalgaon → Azadpur corridor produced an average net margin of ₹341/quintal and remained profitable in 61% of observed trading days

---

## 🧠 Engineering Challenges Solved

### Data Quality
Government mandi datasets contained inconsistent market names.

Solution:
- Applied fuzzy matching using RapidFuzz
- Used similarity thresholds and validation checks

### Reliable Opportunity Detection
Simple price-gap ranking created false opportunities.

Solution:
- Added persistence scoring
- Ranked routes by repeatability instead of single-day spikes

### Data Pipeline Errors
Distance mapping issues silently removed market pairs.

Solution:
- Debugged joins
- Added validation checks
- Improved route accuracy

---

## 🏗️ Architecture
                  Agmarknet API
                        │
                        ▼
              Data Ingestion Script
                        │
                        ▼
                 Raw CSV Storage
                        │
                        ▼
               Cleaning Pipeline
          (RapidFuzz + Validation)
                        │
                        ▼
                 PostgreSQL Database
                        │
          ┌─────────────┴─────────────┐
          ▼                           ▼
 Arbitrage Engine            Analytics Engine
          │                           │
          └─────────────┬─────────────┘
                        ▼
               Streamlit Dashboard
                        │
                        ▼
              Decision Recommendations


---

## 🛠️ Tech Stack

**Data Engineering**
- Python
- Pandas
- PostgreSQL
- SQLAlchemy

**Analytics**
- Feature Engineering
- Profitability Scoring
- Risk Analysis

**Visualization**
- Streamlit
- Plotly

**AI**
- LLM-based trading summaries

---

## 🎯 Impact

MandiIQ transforms raw mandi price data into actionable trading intelligence by focusing on:

**"Profitable + Repeatable + Realistic opportunities"**

rather than simple price differences.

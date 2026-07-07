from pathlib import Path
import pandas as pd

# ==========================================================
# PATHS
# ==========================================================

ARBITRAGE_FILE = Path("data/analytics/profitable_arbitrage.csv")
OUTPUT_DIR = Path("data/analytics")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================================
# LOAD
# ==========================================================

print("\nLoading profitable arbitrage data...")

df = pd.read_csv(ARBITRAGE_FILE)

df["arrival_date"] = pd.to_datetime(df["arrival_date"])

print(f"Profitable Trades : {len(df):,}")

# ==========================================================
# TOTAL TRADING DAYS
# ==========================================================

total_days = df["arrival_date"].nunique()

print(f"Trading Days : {total_days}")

# ==========================================================
# ROUTE ANALYTICS
# ==========================================================

summary = (

    df.groupby(
        [
            "commodity",
            "market_from",
            "district_from",
            "market_to",
            "district_to"
        ]
    )

    .agg(

        avg_profit=("real_profit", "mean"),

        median_profit=("real_profit", "median"),

        max_profit=("real_profit", "max"),

        min_profit=("real_profit", "min"),

        profitable_days=("arrival_date", "nunique"),

        avg_price_gap=("price_gap", "mean"),

        avg_transport=("transport_cost", "mean"),

        avg_distance=("distance_km", "mean"),

        opportunities=("real_profit", "count")

    )

    .reset_index()

)

# ==========================================================
# PERSISTENCE
# ==========================================================

summary["persistence_percent"] = (

    summary["profitable_days"]

    / total_days

) * 100

# ==========================================================
# COMPOSITE SCORE
# ==========================================================

summary["score"] = (

    summary["avg_profit"]

    *

    summary["persistence_percent"]

) / 100

summary = summary.sort_values(
    "score",
    ascending=False
)

# ==========================================================
# SAVE ROUTE SUMMARY
# ==========================================================

summary.to_csv(
    OUTPUT_DIR / "market_opportunity_summary.csv",
    index=False
)

# ==========================================================
# EXECUTIVE METRICS
# ==========================================================

headline = {

    "commodity": df["commodity"].iloc[0],

    "total_routes": len(summary),

    "avg_profit": summary["avg_profit"].mean(),

    "median_profit": summary["median_profit"].median(),

    "best_profit": summary["max_profit"].max(),

    "avg_persistence": summary["persistence_percent"].mean(),

    "best_persistence": summary["persistence_percent"].max(),

    "total_opportunities": len(df),

    "trading_days": total_days

}

pd.DataFrame([headline]).to_csv(
    OUTPUT_DIR / "executive_summary.csv",
    index=False
)

# ==========================================================
# PRINT
# ==========================================================

print("\n" + "=" * 60)
print("EXECUTIVE SUMMARY")
print("=" * 60)

print(f"Commodity                  : {headline['commodity']}")
print(f"Unique Routes              : {headline['total_routes']}")
print(f"Trading Days               : {headline['trading_days']}")
print(f"Total Opportunities        : {headline['total_opportunities']}")
print(f"Average Profit             : Rs {headline['avg_profit']:.2f}/quintal")
print(f"Median Profit              : Rs {headline['median_profit']:.2f}/quintal")
print(f"Highest Profit             : Rs {headline['best_profit']:.2f}/quintal")
print(f"Average Persistence        : {headline['avg_persistence']:.2f}%")
print(f"Best Persistence           : {headline['best_persistence']:.2f}%")

print("\nTop 15 Routes\n")

print(summary.head(15).to_string(index=False))

print("\nFiles Saved")
print("----------------------------------------")
print("market_opportunity_summary.csv")
print("executive_summary.csv")
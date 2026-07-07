from pathlib import Path
import pandas as pd

# ==========================================================
# PATHS
# ==========================================================

CLEAN_DATA = Path("data/cleaned/clean_prices.csv")
DISTANCE_DATA = Path("data/processed/market_distances.csv")
OUTPUT_DIR = Path("data/analytics")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================================
# BUSINESS ASSUMPTIONS
# ==========================================================

TRANSPORT_COST_PER_KM = 2.0      # Rs/km/quintal
SPOILAGE_PERCENT = 0.05          # 5%
EXECUTION_BUFFER = 50            # Rs/quintal
MIN_DISTANCE = 50                # km
MIN_REAL_PROFIT = 100            # Rs/quintal

# ==========================================================
# LOAD
# ==========================================================

print("\nLoading datasets...")

prices = pd.read_csv(CLEAN_DATA)
distances = pd.read_csv(DISTANCE_DATA)

prices["arrival_date"] = pd.to_datetime(prices["arrival_date"])

# Remove duplicate distance routes
distances = distances.drop_duplicates(
    subset=["market_from", "market_to"]
)

print(f"Price Records : {len(prices):,}")
print(f"Distance Routes : {len(distances):,}")

# ==========================================================
# REMOVE PRIVATE MARKETS
# ==========================================================

REMOVE_KEYWORDS = (
    "Producer|Company|Society|Limited|Private|Multistate|CoOp|Krushi Market"
)

prices = prices[
    ~prices["market"].str.contains(
        REMOVE_KEYWORDS,
        case=False,
        regex=True,
        na=False
    )
].copy()

print(f"After Market Filter : {len(prices):,}")

# ==========================================================
# DAILY PRICE AGGREGATION
# ==========================================================

prices = (
    prices
    .groupby(
        [
            "arrival_date",
            "commodity",
            "market",
            "district",
            "state"
        ],
        as_index=False
    )
    .agg(
        buy_sell_price=("modal_price", "mean")
    )
)

print(f"After Aggregation : {len(prices):,}")

# ==========================================================
# CREATE MARKET PAIRS
# ==========================================================

left = prices.rename(columns={
    "market": "market_from",
    "district": "district_from",
    "state": "state_from",
    "buy_sell_price": "buy_price"
})

right = prices.rename(columns={
    "market": "market_to",
    "district": "district_to",
    "state": "state_to",
    "buy_sell_price": "sell_price"
})

merged = left.merge(
    right,
    on=["arrival_date", "commodity"]
)

# ==========================================================
# REMOVE INVALID PAIRS
# ==========================================================

# Same market
merged = merged[
    merged["market_from"] != merged["market_to"]
]

# Same district
merged = merged[
    merged["district_from"] != merged["district_to"]
]

# Only cheaper -> expensive
merged = merged[
    merged["buy_price"] < merged["sell_price"]
]

# Remove duplicate comparisons
merged = merged.drop_duplicates(
    subset=[
        "arrival_date",
        "market_from",
        "market_to"
    ]
)

print(f"Market Comparisons : {len(merged):,}")

# ==========================================================
# MERGE DISTANCES
# ==========================================================

merged = merged.merge(
    distances,
    on=[
        "market_from",
        "market_to",
        "state_from",
        "state_to"
    ],
    how="inner"
)

print(f"After Distance Merge : {len(merged):,}")

merged = merged[
    merged["distance_km"] >= MIN_DISTANCE
]

print(f"After Distance Filter ({MIN_DISTANCE} km): {len(merged):,}")

# ==========================================================
# COST CALCULATIONS
# ==========================================================

merged["price_gap"] = (
    merged["sell_price"] -
    merged["buy_price"]
)

merged = merged[
    merged["price_gap"] > 0
]

merged["transport_cost"] = (
    merged["distance_km"] *
    TRANSPORT_COST_PER_KM
)

merged["spoilage_cost"] = (
    merged["buy_price"] *
    SPOILAGE_PERCENT
)

merged["execution_cost"] = EXECUTION_BUFFER

merged["real_profit"] = (
    merged["price_gap"]
    - merged["transport_cost"]
    - merged["spoilage_cost"]
    - merged["execution_cost"]
)

# ==========================================================
# KEEP ONLY REAL OPPORTUNITIES
# ==========================================================

profitable = merged[
    merged["real_profit"] >= MIN_REAL_PROFIT
].copy()

profitable = profitable.sort_values(
    by=[
        "real_profit",
        "distance_km"
    ],
    ascending=[False, True]
)

# ==========================================================
# SAVE
# ==========================================================

columns = [

    "arrival_date",
    "commodity",

    "market_from",
    "district_from",
    "state_from",

    "market_to",
    "district_to",
    "state_to",

    "buy_price",
    "sell_price",

    "price_gap",

    "distance_km",

    "transport_cost",
    "spoilage_cost",
    "execution_cost",

    "real_profit"

]

profitable = profitable[columns]

outfile = OUTPUT_DIR / "profitable_arbitrage.csv"

profitable.to_csv(
    outfile,
    index=False
)

# ==========================================================
# SUMMARY
# ==========================================================

success_rate = (
    len(profitable) / len(merged) * 100
    if len(merged) > 0 else 0
)

print("\n" + "=" * 60)
print("REALIZABLE ARBITRAGE SUMMARY")
print("=" * 60)

print(f"Total Comparisons            : {len(merged):,}")
print(f"Profitable Opportunities     : {len(profitable):,}")
print(f"Profitable Percentage        : {success_rate:.2f}%")
print(f"Average Real Profit          : Rs {profitable['real_profit'].mean():.2f}/quintal")
print(f"Median Real Profit           : Rs {profitable['real_profit'].median():.2f}/quintal")
print(f"Maximum Real Profit          : Rs {profitable['real_profit'].max():.2f}/quintal")
print(f"Minimum Profit Threshold     : Rs {MIN_REAL_PROFIT}/quintal")

print("\nSaved to:")
print(outfile)

print("\nTop 20 Opportunities\n")

print(
    profitable[
        [
            "arrival_date",
            "market_from",
            "district_from",
            "market_to",
            "district_to",
            "price_gap",
            "distance_km",
            "real_profit"
        ]
    ]
    .head(20)
    .to_string(index=False)
)
"""
MandiIQ route analytics v2
==========================
Replaces the old arbitrage + analytics scripts.

What changed versus v1
----------------------
1. Keeps EVERY day a route could have been traded, including losing days.
   (v1 kept only profitable rows, so averages were survivor-biased.)
2. Persistence = profitable days / days the route was observable (per route).
   (v1 divided by the number of days that had any profitable trade.)
3. Sells at the NEXT day's price (LAG_DAYS) because goods take time to travel.
4. Every cost assumption is one named parameter, so it can be tested.
5. avg_profit is already NET of transport, spoilage, fees and buffer.
   The app must NOT subtract transport again.

Output files keep the old column names so the deployed app keeps working.
Run from the project root:  python scripts/arbitrage_v2.py
"""

from pathlib import Path

import pandas as pd

CLEAN_DATA = Path("data/cleaned/clean_prices.csv")
DISTANCE_DATA = Path("data/processed/market_distances.csv")
OUTPUT_DIR = Path("data/analytics")

# ----------------------------------------------------------
# BUSINESS ASSUMPTIONS  (change here, nowhere else)
# ----------------------------------------------------------
DEFAULTS = dict(
    transport_per_km=0.5,   # Rs per km per quintal. VERIFY with a real transporter quote.
    spoilage_pct=0.05,      # share of buy price lost to spoilage / shrinkage
    execution_buffer=50,    # Rs per quintal: loading, unloading, misc.
    market_fees_pct=0.0,    # share of sell price: mandi fee / commission. Set once known.
    min_distance=50,        # km, ignore very short hops
    min_real_profit=100,    # Rs per quintal needed to count a day as "profitable"
    lag_days=1,             # days between buying and selling
)

MIN_DAYS_OBSERVED = 10      # routes with less history are not ranked

REMOVE_KEYWORDS = (
    "Producer|Company|Society|Limited|Private|Multistate|CoOp|Krushi Market"
)


# ----------------------------------------------------------
# LOADERS
# ----------------------------------------------------------
def load_prices() -> pd.DataFrame:
    prices = pd.read_csv(CLEAN_DATA, parse_dates=["arrival_date"])

    prices = prices[
        ~prices["market"].str.contains(
            REMOVE_KEYWORDS, case=False, regex=True, na=False
        )
    ]
    prices = prices.dropna(subset=["modal_price"])
    prices = prices[prices["modal_price"] > 0]

    return prices.groupby(
        ["arrival_date", "commodity", "market", "district", "state"],
        as_index=False,
    ).agg(price=("modal_price", "mean"))


def load_routes() -> pd.DataFrame:
    """Distances in BOTH directions (A->B and B->A)."""
    d = pd.read_csv(DISTANCE_DATA)
    keys = ["market_from", "market_to", "state_from", "state_to"]

    reverse = d.rename(columns={
        "market_from": "market_to", "market_to": "market_from",
        "state_from": "state_to", "state_to": "state_from",
    })

    routes = pd.concat([d, reverse], ignore_index=True)
    routes = routes.drop_duplicates(subset=keys)
    return routes[keys + ["distance_km"]]


# ----------------------------------------------------------
# PANEL: one row per route per day, profitable or not
# ----------------------------------------------------------
def build_panel(prices=None, routes=None, **overrides) -> pd.DataFrame:
    p = {**DEFAULTS, **overrides}

    if prices is None:
        prices = load_prices()
    if routes is None:
        routes = load_routes()

    routes = routes[routes["distance_km"] >= p["min_distance"]]

    buy = prices.rename(columns={
        "market": "market_from", "district": "district_from",
        "state": "state_from", "price": "buy_price",
    })
    sell = prices.rename(columns={
        "market": "market_to", "district": "district_to",
        "state": "state_to", "price": "sell_price",
    })

    sell_key = ["arrival_date", "commodity", "market_to", "state_to"]

    # price the trader sells at: buy date + lag
    sell_future = sell.copy()
    sell_future["arrival_date"] = (
        sell_future["arrival_date"] - pd.Timedelta(days=p["lag_days"])
    )

    # price the trader can SEE today at the destination (for baselines)
    sell_today = sell[sell_key + ["sell_price"]].rename(
        columns={"sell_price": "sell_price_today"}
    )

    panel = (
        buy.merge(routes, on=["market_from", "state_from"])
        .merge(sell_future, on=sell_key)
        .merge(sell_today, on=sell_key, how="left")
    )

    panel = panel[panel["district_from"] != panel["district_to"]].copy()

    panel["price_gap"] = panel["sell_price"] - panel["buy_price"]
    panel["transport_cost"] = panel["distance_km"] * p["transport_per_km"]
    panel["spoilage_cost"] = panel["buy_price"] * p["spoilage_pct"]
    panel["fees_cost"] = panel["sell_price"] * p["market_fees_pct"]
    panel["execution_cost"] = p["execution_buffer"]

    total_cost = (
        panel["transport_cost"] + panel["spoilage_cost"]
        + panel["fees_cost"] + panel["execution_cost"]
    )

    panel["real_profit"] = panel["price_gap"] - total_cost
    panel["visible_profit"] = (
        panel["sell_price_today"] - panel["buy_price"]
    ) - total_cost
    panel["is_profitable"] = panel["real_profit"] >= p["min_real_profit"]

    return panel


# ----------------------------------------------------------
# ROUTE SUMMARY (what the app reads)
# ----------------------------------------------------------
def summarise(panel: pd.DataFrame, min_days: int = MIN_DAYS_OBSERVED):
    keys = ["commodity", "market_from", "district_from",
            "market_to", "district_to"]

    s = panel.groupby(keys).agg(
        days_observed=("arrival_date", "nunique"),
        profitable_days=("is_profitable", "sum"),
        avg_profit=("real_profit", "mean"),          # ALL days, net of costs
        median_profit=("real_profit", "median"),
        std_profit=("real_profit", "std"),
        max_profit=("real_profit", "max"),
        min_profit=("real_profit", "min"),
        avg_price_gap=("price_gap", "mean"),
        avg_transport=("transport_cost", "mean"),
        avg_distance=("distance_km", "mean"),
    ).reset_index()

    when_profitable = (
        panel[panel["is_profitable"]]
        .groupby(keys)["real_profit"].mean()
        .rename("avg_profit_when_profitable")
        .reset_index()
    )
    s = s.merge(when_profitable, on=keys, how="left")

    s["persistence_percent"] = s["profitable_days"] / s["days_observed"] * 100

    # opportunity score: expected profit weighted by how often it works
    s["score"] = s["avg_profit"].clip(lower=0) * s["persistence_percent"] / 100

    dropped = (s["days_observed"] < min_days).sum()
    s = s[s["days_observed"] >= min_days]
    s = s.sort_values("score", ascending=False).reset_index(drop=True)

    return s, dropped


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("\nBuilding route-day panel (all days, wins and losses)...")
    panel = build_panel()
    print(f"Route-days            : {len(panel):,}")

    panel.to_csv(OUTPUT_DIR / "all_route_days.csv", index=False)

    summary, dropped = summarise(panel)
    summary.to_csv(OUTPUT_DIR / "market_opportunity_summary.csv", index=False)

    headline = {
        "commodity": panel["commodity"].iloc[0],
        "routes_ranked": len(summary),
        "routes_dropped_low_history": int(dropped),
        "trading_days": panel["arrival_date"].nunique(),
        "route_days": len(panel),
        "share_of_route_days_profitable_pct":
            round(panel["is_profitable"].mean() * 100, 2),
        "avg_real_profit_all_route_days": round(panel["real_profit"].mean(), 2),
        "median_real_profit_all_route_days": round(panel["real_profit"].median(), 2),
        "avg_persistence_pct": round(summary["persistence_percent"].mean(), 2),
        "best_persistence_pct": round(summary["persistence_percent"].max(), 2),
    }
    pd.DataFrame([headline]).to_csv(
        OUTPUT_DIR / "executive_summary.csv", index=False
    )

    print("\n" + "=" * 60)
    print("HONEST SUMMARY (includes losing days)")
    print("=" * 60)
    for k, v in headline.items():
        print(f"{k:42s}: {v}")

    print("\nTop 15 routes\n")
    cols = ["market_from", "market_to", "days_observed", "profitable_days",
            "persistence_percent", "avg_profit", "min_profit", "score"]
    print(summary[cols].head(15).round(1).to_string(index=False))


if __name__ == "__main__":
    main()

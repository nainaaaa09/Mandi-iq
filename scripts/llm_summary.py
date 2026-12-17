
"""
MandiIQ - Decision Rules and Trading Advisor

Single source of truth for:
- Risk classification
- Trade recommendation
- Historical route summary
- Overall market insights

This is rule-based logic, not an LLM.
"""

import pandas as pd

MIN_DAYS_OBSERVED = 10

SAFE_PERSISTENCE = 50
CAREFUL_PERSISTENCE = 20


def risk_label(persistence_percent: float) -> str:
    """Return a consistent historical risk label."""

    persistence = float(persistence_percent)

    if persistence >= SAFE_PERSISTENCE:
        return "🟢 Low"

    if persistence >= CAREFUL_PERSISTENCE:
        return "🟡 Medium"

    return "🔴 High"


def decision(route) -> tuple:
    """
    Return (Streamlit message level, recommendation).

    Levels: success, warning, error
    """

    days = route.get("days_observed", 0)
    persistence = route.get("persistence_percent", 0)
    profit = route.get("avg_profit", 0)

    days = 0 if pd.isna(days) else int(days)
    persistence = 0 if pd.isna(persistence) else float(persistence)
    profit = 0 if pd.isna(profit) else float(profit)

    if days < MIN_DAYS_OBSERVED:
        return (
            "warning",
            "Insufficient historical data. Do not rely on this route recommendation yet."
        )

    if profit <= 0:
        return (
            "error",
            "Avoid this route. Average profit after modelled costs is not positive."
        )

    if persistence >= SAFE_PERSISTENCE:
        return (
            "success",
            "Favourable historical pattern. Recheck current mandi prices before trading."
        )

    if persistence >= CAREFUL_PERSISTENCE:
        return (
            "warning",
            "Trade cautiously. This route has not been consistently profitable."
        )

    return (
        "error",
        "Avoid this route. Historical profitability is too low."
    )


def _number(value, default=0):
    """Safely convert a value to a number."""

    if pd.isna(value):
        return default

    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def generate_summary(
    route_df: pd.DataFrame,
    all_routes: pd.DataFrame = None
) -> str:
    """
    route_df:
        DataFrame containing the selected route (normally one row).

    all_routes:
        Complete route DataFrame for market-wide statistics.
    """

    if route_df is None or route_df.empty:
        return "No route data available for this market."

    route = route_df.iloc[0]

    level, verdict = decision(route)

    market_from = route.get("market_from", "Unknown")
    market_to = route.get("market_to", "Unknown")

    days = int(_number(route.get("days_observed", 0)))
    won = int(_number(route.get("profitable_days", 0)))

    persistence = _number(route.get("persistence_percent", 0))
    avg_profit = _number(route.get("avg_profit", 0))

    max_profit = _number(route.get("max_profit", 0))
    min_profit = _number(route.get("min_profit", 0))

    if days > 0:
        history_text = (
            f"Worked on **{won} of {days} days** "
            f"({persistence:.1f}%)."
        )
    else:
        history_text = "Historical observation count is unavailable."

    text = f"""
# MandiIQ Trading Advisor

## {market_from} → {market_to}

**Recommendation:** {verdict}

**Historical Risk:** {risk_label(persistence)}

---

### Route performance

- {history_text}
- Average profit: **₹{avg_profit:,.2f} per quintal**
- Best observed day: **₹{max_profit:,.2f} per quintal**
- Worst observed day: **₹{min_profit:,.2f} per quintal**

*Profit figures are based on the costs included in the underlying dataset.*

"""

    # Market-wide insights
    if (
        all_routes is not None
        and not all_routes.empty
        and "avg_profit" in all_routes.columns
        and "persistence_percent" in all_routes.columns
    ):
        valid_routes = all_routes.dropna(
            subset=["avg_profit", "persistence_percent"]
        )

        if not valid_routes.empty:
            high_profit = int(
                (valid_routes["avg_profit"] > 200).sum()
            )

            reliable = int(
                (
                    valid_routes["persistence_percent"]
                    >= SAFE_PERSISTENCE
                ).sum()
            )

            market_average = valid_routes["avg_profit"].mean()

            text += f"""
### Overall market insights

- Average profit across routes: **₹{market_average:,.2f} per quintal**
- Routes averaging more than ₹200: **{high_profit}**
- Routes with at least {SAFE_PERSISTENCE}% historical profitability: **{reliable}**

"""

    text += f"""
---

### Trading guidance

- Prefer routes with stronger historical consistency.
- Treat routes below {CAREFUL_PERSISTENCE}% persistence as high risk.
- Recheck both mandi prices before dispatch.
- Account for actual transport, loading, unloading and mandi charges.
- Historical performance is not a forecast or a guarantee of future profit.

"""

    return text

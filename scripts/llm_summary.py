
"""
MandiIQ - Decision Rules and Trading Advisor

Rule-based advisor using historical route performance.
This is not an LLM.
"""

import pandas as pd

MIN_DAYS_OBSERVED = 10
SAFE_PERSISTENCE = 50
CAREFUL_PERSISTENCE = 20


def risk_label(persistence_percent: float) -> str:
    if persistence_percent > SAFE_PERSISTENCE:
        return "🟢 Low"
    elif persistence_percent > CAREFUL_PERSISTENCE:
        return "🟡 Medium"
    return "🔴 High"


def decision(route):
    """
    Returns:
        level: success, warning, or error
        message: decision explanation
    """
    days = int(route.get("days_observed", 0))
    persistence = float(route["persistence_percent"])
    avg_profit = float(route["avg_profit"])

    if days < MIN_DAYS_OBSERVED:
        return (
            "warning",
            "Not enough historical data to judge this route reliably."
        )

    if avg_profit <= 0:
        return (
            "error",
            "Avoid: this route has negative average profit."
        )

    if persistence >= SAFE_PERSISTENCE:
        return (
            "success",
            "Favourable: this route has worked on most observed days."
        )

    if persistence >= CAREFUL_PERSISTENCE:
        return (
            "warning",
            "Trade carefully: this route works only on some days."
        )

    return (
        "error",
        "Avoid: this route rarely produces profitable opportunities."
    )


def generate_summary(
    route_df: pd.DataFrame,
    all_routes: pd.DataFrame = None
) -> str:

    if route_df is None or route_df.empty:
        return "No route data available for this market."

    required = [
        "market_from",
        "market_to",
        "avg_profit",
        "persistence_percent",
        "days_observed",
        "profitable_days",
        "min_profit",
        "max_profit"
    ]

    missing = [col for col in required if col not in route_df.columns]

    if missing:
        return f"Required route data is missing: {missing}"

    route = route_df.iloc[0]

    level, verdict = decision(route)

    days = int(route["days_observed"])
    won = int(route["profitable_days"])
    persistence = float(route["persistence_percent"])

    report = f"""
# 🧅 MandiIQ Trading Advisor

## {route['market_from']} → {route['market_to']}

**Verdict:** {verdict}

**Risk:** {risk_label(persistence)}

---

### What the history says

- Profitable on **{won} of {days} observed days**
- Historical average profit: **₹{route['avg_profit']:.0f}/quintal**
- Best observed day: **₹{route['max_profit']:.0f}/quintal**
- Worst observed day: **₹{route['min_profit']:.0f}/quintal**

"""

    if all_routes is not None and not all_routes.empty:

        avg_market_profit = all_routes["avg_profit"].mean()

        high_profit = int(
            (all_routes["avg_profit"] > 200).sum()
        )

        reliable = int(
            (all_routes["persistence_percent"] >= SAFE_PERSISTENCE).sum()
        )

        report += f"""
### Across all routes

- Average route profit: ₹{avg_market_profit:.0f}/quintal
- Routes averaging more than ₹200: {high_profit}
- Routes with at least {SAFE_PERSISTENCE}% persistence: {reliable}

"""

    report += f"""
---

### Simple Advice

- Prefer routes with at least {SAFE_PERSISTENCE}% historical persistence.
- Treat routes below {CAREFUL_PERSISTENCE}% as high risk.
- Recheck both mandi prices before dispatch.
- Historical performance is not a forecast or guarantee.

"""

    return report

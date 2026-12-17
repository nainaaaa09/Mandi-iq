"""
Decision rules + advisor text for MandiIQ (single source of truth).

The old version of this file had two bugs:
  * it received ONE row, so its "average" and "route counts" were computed
    on a single route and contradicted the dashboard;
  * it always said "YES, trade today" whatever the risk.

Now the app and the advisor both call decision() and risk_label(),
so they can never disagree.

NOTE: this is rule-based text, not an LLM. Call it "data-driven advisor"
until a real LLM layer is added.
"""

import pandas as pd

MIN_DAYS_OBSERVED = 10
SAFE_PERSISTENCE = 50      # % of days the route worked
CAREFUL_PERSISTENCE = 20


def risk_label(persistence_percent: float) -> str:
    if persistence_percent > SAFE_PERSISTENCE:
        return "🟢 Low"
    if persistence_percent > CAREFUL_PERSISTENCE:
        return "🟡 Medium"
    return "🔴 High"


def decision(route) -> tuple[str, str]:
    """Returns (level, message). level is 'success' | 'warning' | 'error'."""
    days = route.get("days_observed", MIN_DAYS_OBSERVED)
    persistence = route["persistence_percent"]

    if days < MIN_DAYS_OBSERVED:
        return "warning", "Not enough history on this route to judge it reliably."
    if route["avg_profit"] <= 0:
        return "error", "Avoid: this route has lost money on average."
    if persistence >= SAFE_PERSISTENCE:
        return "success", "Favourable: this route has worked on most days."
    if persistence >= CAREFUL_PERSISTENCE:
        return "warning", "Trade carefully: this route works only some days."
    return "error", "Avoid: this route rarely works."


def generate_summary(route_df: pd.DataFrame, all_routes: pd.DataFrame = None) -> str:
    """route_df: one-row frame with the chosen route.
    all_routes: the full route table, used for market-wide context."""
    if route_df.empty:
        return "No route data available for this market."

    r = route_df.iloc[0]
    _, verdict = decision(r)

    days = int(r.get("days_observed", 0))
    won = int(r.get("profitable_days", 0))

    text = f"""
# 🧅 MandiIQ Trading Advisor

## {r['market_from']} → {r['market_to']}

**Verdict:** {verdict}

**Risk:** {risk_label(r['persistence_percent'])}

---

### What the history says

- Worked on **{won} of {days} days** ({r['persistence_percent']:.1f}%)
- Average profit over **all** days: **₹{r['avg_profit']:.0f} per quintal** (after transport, spoilage and costs)
- Best day: ₹{r['max_profit']:.0f} | Worst day: ₹{r['min_profit']:.0f} per quintal
"""

    if all_routes is not None and not all_routes.empty:
        high_profit = int((all_routes["avg_profit"] > 200).sum())
        reliable = int(
            (all_routes["persistence_percent"] > SAFE_PERSISTENCE).sum()
        )
        text += f"""
### Across all routes

- Average profit: ₹{all_routes['avg_profit'].mean():.0f} per quintal
- Routes averaging more than ₹200: {high_profit}
- Routes that worked on more than {SAFE_PERSISTENCE}% of days: {reliable}
"""

    text += f"""
---

### Simple advice

- Prefer routes that worked on more than {SAFE_PERSISTENCE}% of days.
- Treat routes below {CAREFUL_PERSISTENCE}% as high risk.
- Recheck both mandi prices before dispatch.
- These are historical patterns, not a forecast or a guarantee.
"""
    return text

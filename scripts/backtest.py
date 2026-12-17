"""
MandiIQ walk-forward backtest
=============================
Question answered: "If a trader had followed MandiIQ every day, would they
have earned more than with simple alternatives?"

Rules that keep it honest
-------------------------
* On each day, a recommendation uses only history that was already known
  (outcomes of trades that finished before that morning).
* Realised profit is the real_profit of the route actually picked that day,
  losing days included.
* Baselines are evaluated on exactly the same decision points.

Run from the project root:  python scripts/backtest.py
"""

from pathlib import Path

import pandas as pd

try:
    from scripts.arbitrage_v2 import (DEFAULTS, build_panel, load_prices,
                                      load_routes)
except ImportError:  # running as `python scripts/backtest.py`
    from arbitrage_v2 import DEFAULTS, build_panel, load_prices, load_routes

OUTPUT_DIR = Path("data/analytics")

MIN_HISTORY = 10          # past observations a route needs before it is rankable
TRADE_MIN_WIN = 0.30      # MandiIQ trades only if the route worked >= 30% of past days
QUINTALS = 100            # for the "total profit" column
SENSITIVITY_RATES = [0.3, 0.5, 1.0, 2.0]   # Rs per km per quintal


def add_history(panel: pd.DataFrame, lag_days: int) -> pd.DataFrame:
    """Rolling route history using only outcomes known before each day."""
    panel = panel.sort_values(
        ["market_from", "market_to", "arrival_date"]
    ).copy()

    # a trade bought on day d-1 is only sold on day d, so skip lag_days + 1 rows
    shift = lag_days + 1
    grp = panel.groupby(["market_from", "market_to"], sort=False)

    panel["hist_mean"] = grp["real_profit"].transform(
        lambda s: s.shift(shift).expanding(min_periods=MIN_HISTORY).mean()
    )
    panel["hist_win"] = grp["is_profitable"].transform(
        lambda s: s.astype(float).shift(shift)
        .expanding(min_periods=MIN_HISTORY).mean()
    )
    # tiny tie-break on hist_mean so that when every route scores 0,
    # the least-bad route is chosen instead of an arbitrary one
    panel["hist_score"] = (
        panel["hist_mean"].clip(lower=0) * panel["hist_win"]
        + 1e-6 * panel["hist_mean"]
    )
    return panel


def _stats(name: str, realised: pd.Series, n_decisions: int) -> dict:
    realised = realised.dropna()
    if realised.empty:
        return {"strategy": name, "trades": 0, "decision_points": n_decisions}
    return {
        "strategy": name,
        "decision_points": n_decisions,
        "trades": len(realised),
        "avg_profit_per_quintal": round(realised.mean(), 1),
        "median_profit": round(realised.median(), 1),
        "win_rate_pct": round((realised > 0).mean() * 100, 1),
        "worst_5pct_profit": round(realised.quantile(0.05), 1),
        "total_profit_100q": round(realised.sum() * QUINTALS, 0),
    }


def evaluate(panel: pd.DataFrame) -> pd.DataFrame:
    keys = ["arrival_date", "market_from"]

    candidates = panel.dropna(subset=["hist_score"])
    if candidates.empty:
        return pd.DataFrame()

    # MandiIQ: best historical score from each market each day
    mq = candidates.loc[candidates.groupby(keys)["hist_score"].idxmax()]
    decision_points = mq[keys]
    n = len(decision_points)

    # MandiIQ with a "no-trade" rule
    mq_filtered = mq[(mq["hist_mean"] > 0) & (mq["hist_win"] >= TRADE_MIN_WIN)]

    # Baselines on the SAME decision points
    sub = panel.merge(decision_points, on=keys)

    # A: pick the route that looks best on today's visible prices
    visible = sub.dropna(subset=["visible_profit"])
    best_today = visible.loc[visible.groupby(keys)["visible_profit"].idxmax()]

    # B: pick a random route (expected value = average of all routes)
    random_pick = sub.groupby(keys)["real_profit"].mean()

    rows = [
        _stats("MandiIQ (always trade)", mq["real_profit"], n),
        _stats(f"MandiIQ (trade only if past win rate >= {TRADE_MIN_WIN:.0%})",
               mq_filtered["real_profit"], n),
        _stats("Baseline: best price gap visible today",
               best_today["real_profit"], n),
        _stats("Baseline: random route", random_pick, n),
    ]
    return pd.DataFrame(rows)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    prices = load_prices()
    routes = load_routes()
    lag = DEFAULTS["lag_days"]

    base_rate = DEFAULTS["transport_per_km"]
    panel = add_history(build_panel(prices, routes), lag)
    result = evaluate(panel)

    if result.empty:
        print("Not enough history to backtest. Need more days of data.")
        return

    result.to_csv(OUTPUT_DIR / "backtest_results.csv", index=False)

    print("\n" + "=" * 70)
    print(f"BACKTEST  (freight Rs {base_rate}/km/quintal, lag {lag} day)")
    print("=" * 70)
    print(result.to_string(index=False))

    # ---- sensitivity to the freight assumption ----
    sens = []
    for rate in SENSITIVITY_RATES:
        pnl = add_history(build_panel(prices, routes, transport_per_km=rate), lag)
        res = evaluate(pnl)
        if res.empty:
            continue
        res.insert(0, "freight_rs_per_km_per_quintal", rate)
        sens.append(res)

    if sens:
        sens = pd.concat(sens, ignore_index=True)
        sens.to_csv(OUTPUT_DIR / "backtest_sensitivity.csv", index=False)
        print("\n" + "=" * 70)
        print("SENSITIVITY TO FREIGHT COST")
        print("=" * 70)
        cols = ["freight_rs_per_km_per_quintal", "strategy", "trades",
                "avg_profit_per_quintal", "win_rate_pct"]
        print(sens[cols].to_string(index=False))


if __name__ == "__main__":
    main()

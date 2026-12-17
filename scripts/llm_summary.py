import pandas as pd


def generate_summary(df: pd.DataFrame):

    if df.empty:
        return "No profitable opportunities found."

    best = df.iloc[0]

    avg_profit = df["avg_profit"].mean()

    high_profit = len(df[df["avg_profit"] > 200])

    persistent = len(df[df["persistence_percent"] > 20])

    report = f"""
# 🧅 MandiIQ AI Trading Advisor

## 📢 Today's Recommendation

✅ Buy from **{best['market_from']}**

🚛 Sell at **{best['market_to']}**

💰 Expected Profit

Rs {best['avg_profit']:.0f} per quintal

🎯 Confidence

{best['persistence_percent']:.1f}%


---

## Should you trade today?

YES.

This route has one of the highest historical profits and has remained profitable on many trading days.

---

## Risk Level

"""

    if best["persistence_percent"] > 50:
        report += "🟢 LOW RISK\n"

    elif best["persistence_percent"] > 20:
        report += "🟡 MEDIUM RISK\n"

    else:
        report += "🔴 HIGH RISK\n"

    report += f"""

---

## Top Insights

• Average profit across routes

Rs {avg_profit:.0f}/quintal

• Routes earning more than Rs200

{high_profit}

• Consistently profitable routes

{persistent}

---

## Simple Advice

✔ Transport goods early morning.

✔ Focus on high-confidence routes.

✔ Avoid routes below 10% persistence.

✔ Recheck prices before dispatch.

"""

    return report
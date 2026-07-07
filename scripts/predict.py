from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.metrics import mean_absolute_error, r2_score, accuracy_score, roc_auc_score

# ==========================================================
# PATHS
# ==========================================================

INPUT_FILE = Path("data/analytics/profitable_arbitrage.csv")
OUTPUT_DIR = Path("data/analytics")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================================
# LOAD
# ==========================================================

print("\nLoading arbitrage data for modeling...")

df = pd.read_csv(INPUT_FILE)
df["arrival_date"] = pd.to_datetime(df["arrival_date"])

print(f"Rows loaded : {len(df):,}")

# ==========================================================
# SORT (required before rolling calculations)
# ==========================================================

df = df.sort_values(
    ["market_from", "market_to", "arrival_date"]
).reset_index(drop=True)

# ==========================================================
# FEATURE ENGINEERING
# ==========================================================

df["avg_price_gap_7d"] = (
    df.groupby(["market_from", "market_to"])["price_gap"]
    .transform(lambda x: x.shift(1).rolling(window=7, min_periods=1).mean())
)
df["avg_price_gap_7d"] = df["avg_price_gap_7d"].fillna(df["price_gap"].mean())

df["day_of_week"] = df["arrival_date"].dt.dayofweek   # 0=Monday
df["month"] = df["arrival_date"].dt.month

df["route_avg_profit_so_far"] = (
    df.groupby(["market_from", "market_to"])["real_profit"]
    .transform(lambda x: x.shift(1).expanding().mean())
)
df["route_avg_profit_so_far"] = df["route_avg_profit_so_far"].fillna(df["real_profit"].mean())

print("Features created: avg_price_gap_7d, day_of_week, month, route_avg_profit_so_far")

# ==========================================================
# TRAIN / TEST SPLIT — by date, not random (avoids leakage)
# ==========================================================

unique_dates = sorted(df["arrival_date"].unique())
split_index = int(len(unique_dates) * 0.8)
split_date = unique_dates[split_index]

train = df[df["arrival_date"] < split_date]
test = df[df["arrival_date"] >= split_date]

print(f"\nSplit date       : {pd.Timestamp(split_date).date()}")
print(f"Train rows       : {len(train):,}")
print(f"Test rows        : {len(test):,}")

if len(test) < 10:
    print("\nWarning: test set is very small - treat MAE/R2 as indicative, not conclusive.")

# ==========================================================
# REGRESSION MODEL
# ==========================================================

FEATURES = [
    "distance_km",
    "avg_price_gap_7d",
    "day_of_week",
    "month",
    "route_avg_profit_so_far",
]

TARGET = "real_profit"

model = RandomForestRegressor(
    n_estimators=200,
    max_depth=6,
    random_state=42
)

model.fit(train[FEATURES], train[TARGET])
preds = model.predict(test[FEATURES])

mae = mean_absolute_error(test[TARGET], preds)
r2 = r2_score(test[TARGET], preds)

# --- Baseline comparison ---
baseline_pred = train["real_profit"].mean()
baseline_mae = mean_absolute_error(test["real_profit"], [baseline_pred] * len(test))

print("\n" + "=" * 60)
print("REGRESSION MODEL PERFORMANCE")
print("=" * 60)
print(f"Baseline (mean) MAE : Rs {baseline_mae:.2f}/quintal")
print(f"Model MAE           : Rs {mae:.2f}/quintal")
print(f"R2                  : {r2:.3f}")

# ==========================================================
# FEATURE IMPORTANCE
# ==========================================================

importance = pd.DataFrame({
    "feature": FEATURES,
    "importance": model.feature_importances_
}).sort_values("importance", ascending=False)

print("\nFeature Importance (Regression)\n")
print(importance.to_string(index=False))

# ==========================================================
# SAVE REGRESSION PREDICTIONS
# ==========================================================

results = test[["arrival_date", "market_from", "market_to", "real_profit"]].copy()
results["predicted_profit"] = preds
results["error"] = results["real_profit"] - results["predicted_profit"]

results.to_csv(OUTPUT_DIR / "profit_predictions.csv", index=False)
importance.to_csv(OUTPUT_DIR / "feature_importance.csv", index=False)

print("\nSaved:")
print(" data/analytics/profit_predictions.csv")
print(" data/analytics/feature_importance.csv")

# ==========================================================
# CLASSIFICATION MODEL (High vs Low Profit)
# ==========================================================

print("\n" + "=" * 60)
print("CLASSIFICATION MODEL (High vs Low Profit)")
print("=" * 60)

df["is_high_profit"] = (df["real_profit"] > df["real_profit"].median()).astype(int)

train_c = df[df["arrival_date"] < split_date]
test_c = df[df["arrival_date"] >= split_date]

clf = RandomForestClassifier(n_estimators=200, max_depth=5, random_state=42)
clf.fit(train_c[FEATURES], train_c["is_high_profit"])

preds_c = clf.predict(test_c[FEATURES])
probs_c = clf.predict_proba(test_c[FEATURES])[:, 1]

accuracy = accuracy_score(test_c["is_high_profit"], preds_c)
auc = roc_auc_score(test_c["is_high_profit"], probs_c)

print(f"Accuracy : {accuracy:.3f}")
print(f"AUC      : {auc:.3f}")

clf_importance = pd.DataFrame({
    "feature": FEATURES,
    "importance": clf.feature_importances_
}).sort_values("importance", ascending=False)

print("\nFeature Importance (Classification)\n")
print(clf_importance.to_string(index=False))

# ==========================================================
# SAVE CLASSIFICATION RESULTS
# ==========================================================

clf_results = test_c[["arrival_date", "market_from", "market_to", "real_profit", "is_high_profit"]].copy()
clf_results["predicted_class"] = preds_c
clf_results["predicted_probability"] = probs_c

clf_results.to_csv(OUTPUT_DIR / "profit_classification.csv", index=False)
clf_importance.to_csv(OUTPUT_DIR / "classification_feature_importance.csv", index=False)

print("\nSaved:")
print(" data/analytics/profit_classification.csv")
print(" data/analytics/classification_feature_importance.csv")
import pandas as pd

ingested = set(pd.read_csv("data/processed/merged_prices.csv")["market"].unique())
geocoded = set(pd.read_csv("data/lookup/market_coordinates.csv")["market"].unique())

missing = ingested - geocoded
print(f"Markets dropped before distance step: {len(missing)}")
print(sorted(missing))
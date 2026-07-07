from pathlib import Path
import pandas as pd
from geopy.distance import geodesic
from itertools import combinations

# ============================================
# PATHS
# ============================================

INPUT = Path("data/lookup/market_coordinates.csv")

OUTPUT = Path("data/processed/market_distances.csv")

# ============================================
# LOAD
# ============================================

markets = pd.read_csv(INPUT)

markets = markets.dropna(
    subset=["latitude", "longitude"]
)

markets = markets.drop_duplicates(
    subset=["clean_market"]
)

print(f"Markets Loaded : {len(markets)}")

# ============================================
# DISTANCES
# ============================================

rows = []

pairs = combinations(
    markets.itertuples(index=False),
    2
)

for m1, m2 in pairs:

    distance = geodesic(

        (m1.latitude, m1.longitude),

        (m2.latitude, m2.longitude)

    ).km

    rows.append({

        "market_from": m1.clean_market,

        "market_to": m2.clean_market,

        "state_from": m1.state,

        "state_to": m2.state,

        "distance_km": round(distance,2)

    })

distances = pd.DataFrame(rows)

distances.to_csv(
    OUTPUT,
    index=False
)

print()

print("="*50)

print("Distance Matrix Generated")

print("="*50)

print()

print(f"Pairs : {len(distances)}")

print()

print(distances.head())
from pathlib import Path
import pandas as pd
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from tqdm import tqdm
import re
import time

# =====================================================
# PATHS
# =====================================================

INPUT_FILE = Path("data/cleaned/clean_prices.csv")
OUTPUT_FILE = Path("data/lookup/market_coordinates.csv")

# =====================================================
# LOAD DATA
# =====================================================

df = pd.read_csv(INPUT_FILE)

markets = (
    df[
        ["market", "district", "state"]
    ]
    .drop_duplicates()
    .sort_values(["state", "district", "market"])
    .reset_index(drop=True)
)

print("=" * 60)
print(f"Unique Markets : {len(markets)}")
print("=" * 60)

# =====================================================
# GEOCODER
# =====================================================

geolocator = Nominatim(user_agent="mandiiq")

geocode = RateLimiter(
    geolocator.geocode,
    min_delay_seconds=1
)

# =====================================================
# CLEAN MARKET NAME
# =====================================================

def clean_market_name(name):

    name = str(name)

    # Remove APMC
    name = re.sub(r"\bAPMC\b", "", name, flags=re.IGNORECASE)

    # Remove Agriculture Produce Market Committee
    name = re.sub(
        r"AGRICULTURE PRODUCE MARKET COMITEE",
        "",
        name,
        flags=re.IGNORECASE,
    )

    # Remove brackets but keep text
    name = name.replace("(", " ")
    name = name.replace(")", " ")

    # Remove commas
    name = name.replace(",", " ")

    # Remove duplicate spaces
    name = " ".join(name.split())

    return name.strip()

# =====================================================
# FETCH COORDINATES
# =====================================================

results = []

for _, row in tqdm(markets.iterrows(), total=len(markets)):

    market = clean_market_name(row.market)

    queries = [

        f"{market}, {row.district}, {row.state}, India",

        f"{market}, {row.state}, India",

        f"{row.district}, {row.state}, India",

        f"{row.state}, India"
    ]

    location = None
    used_query = None

    for query in queries:

        try:

            location = geocode(query)

            if location:

                used_query = query

                break

        except Exception:

            continue

    if location:

        results.append({

            "market": row.market,

            "clean_market": market,

            "district": row.district,

            "state": row.state,

            "latitude": location.latitude,

            "longitude": location.longitude,

            "matched_query": used_query,

            "address": location.address,

            "status": "FOUND"

        })

    else:

        results.append({

            "market": row.market,

            "clean_market": market,

            "district": row.district,

            "state": row.state,

            "latitude": None,

            "longitude": None,

            "matched_query": None,

            "address": None,

            "status": "NOT_FOUND"

        })

coordinates = pd.DataFrame(results)

coordinates.to_csv(
    OUTPUT_FILE,
    index=False
)

print("\n")

print("=" * 60)
print("GEOCODING SUMMARY")
print("=" * 60)

print(f"Total Markets : {len(coordinates)}")

print(f"Found         : {(coordinates.status=='FOUND').sum()}")

print(f"Not Found     : {(coordinates.status=='NOT_FOUND').sum()}")

print()

print("Success Rate : {:.2f}%".format(
    (coordinates.status=="FOUND").mean()*100
))

print()

print("Saved to")

print(OUTPUT_FILE)
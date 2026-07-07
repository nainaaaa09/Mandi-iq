import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
import pandas as pd

load_dotenv()

engine = create_engine(os.getenv("DB_URL"))

pd.read_csv("data/cleaned/clean_prices.csv").to_sql(
    "clean_prices", engine, if_exists="replace", index=False
)
pd.read_csv("data/processed/market_distances.csv").to_sql(
    "market_distances", engine, if_exists="replace", index=False
)
pd.read_csv("data/analytics/market_opportunity_summary.csv").to_sql(
    "market_opportunity_summary", engine, if_exists="replace", index=False
)

print("Tables loaded: clean_prices, market_distances, market_opportunity_summary")
from pathlib import Path
import pandas as pd

# ==========================================================
# CONFIGURATION
# ==========================================================

RAW_FOLDER = Path("data/raw")
PROCESSED_FOLDER = Path("data/processed")

PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = PROCESSED_FOLDER / "merged_prices.csv"

# Final schema we expect after normalization
REQUIRED_COLUMNS = [
    "arrival_date",
    "commodity",
    "commodity_code",
    "district",
    "grade",
    "market",
    "max_price",
    "min_price",
    "modal_price",
    "state",
    "variety",
]

# ==========================================================
# NORMALIZE COLUMN NAMES
# ==========================================================

def normalize_columns(df):
    """
    Convert all column names into a standard format.

    Example:
    Arrival Date      -> arrival_date
    Arrival_Date      -> arrival_date
    Max Price         -> max_price
    Max_Price         -> max_price
    """

    df.columns = (
        df.columns
        .str.replace("\ufeff", "", regex=False)   # Remove BOM
        .str.strip()
        .str.replace(" ", "_", regex=False)
        .str.replace("-", "_", regex=False)
        .str.lower()
    )

    return df


# ==========================================================
# LOAD ALL CSV FILES
# ==========================================================

def load_all_csvs():

    csv_files = sorted(RAW_FOLDER.glob("*.csv"))

    if len(csv_files) == 0:
        raise Exception("No CSV files found in data/raw")

    print("=" * 60)
    print(f"Found {len(csv_files)} CSV files")
    print("=" * 60)

    dfs = []

    for file in csv_files:

        print(f"\nReading: {file.name}")

        df = pd.read_csv(file)

        df = normalize_columns(df)

        print("Columns:")
        print(df.columns.tolist())

        df["source_file"] = file.name

        dfs.append(df)

    merged = pd.concat(dfs, ignore_index=True)

    return merged


# ==========================================================
# VALIDATE
# ==========================================================

def validate_schema(df):

    missing = []

    for col in REQUIRED_COLUMNS:

        if col not in df.columns:
            missing.append(col)

    if missing:

        print("\nCurrent Columns:")
        print(df.columns.tolist())

        raise Exception(f"\nMissing Columns : {missing}")

    print("\nSchema Validation Passed!")


# ==========================================================
# DATA TYPE CONVERSION
# ==========================================================

def convert_types(df):

    df["arrival_date"] = pd.to_datetime(
        df["arrival_date"],
        dayfirst=True,
        errors="coerce"
    )

    numeric_cols = [
        "min_price",
        "max_price",
        "modal_price",
    ]

    for col in numeric_cols:

        df[col] = (
            df[col]
            .astype(str)
            .str.replace(",", "")
        )

        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


# ==========================================================
# DATASET PROFILE
# ==========================================================

def dataset_profile(df):

    print("\n")
    print("=" * 60)
    print("DATASET PROFILE")
    print("=" * 60)

    print(f"Rows              : {len(df):,}")
    print(f"Columns           : {len(df.columns)}")
    print(f"States            : {df['state'].nunique()}")
    print(f"Districts         : {df['district'].nunique()}")
    print(f"Markets           : {df['market'].nunique()}")
    print(f"Commodities       : {df['commodity'].nunique()}")

    print(
        f"Date Range        : "
        f"{df['arrival_date'].min().date()} "
        f"to "
        f"{df['arrival_date'].max().date()}"
    )

    print("\nMissing Values")

    print("-" * 30)

    print(df.isnull().sum())

    print("=" * 60)


# ==========================================================
# SAVE
# ==========================================================

def save_dataset(df):

    df.to_csv(OUTPUT_FILE, index=False)

    print(f"\nMerged dataset saved to:\n{OUTPUT_FILE}")


# ==========================================================
# MAIN
# ==========================================================

def main():

    print("\nStarting MandiIQ Ingestion Pipeline...\n")

    df = load_all_csvs()

    validate_schema(df)

    df = convert_types(df)

    dataset_profile(df)

    save_dataset(df)

    print("\nPipeline Completed Successfully!")


if __name__ == "__main__":
    main()
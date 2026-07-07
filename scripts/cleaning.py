from pathlib import Path
import pandas as pd
from rapidfuzz import process, fuzz
import logging

# =====================================================
# PATHS
# =====================================================

INPUT_FILE = Path("data/processed/merged_prices.csv")

OUTPUT_FOLDER = Path("data/cleaned")
LOOKUP_FOLDER = Path("data/lookup")
LOG_FOLDER = Path("logs")

OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
LOOKUP_FOLDER.mkdir(parents=True, exist_ok=True)
LOG_FOLDER.mkdir(parents=True, exist_ok=True)

# =====================================================
# LOGGING
# =====================================================

logging.basicConfig(
    filename=LOG_FOLDER / "cleaning.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

# =====================================================
# LOAD DATA
# =====================================================

def load_data():

    print("Loading merged dataset...")

    df = pd.read_csv(INPUT_FILE)

    df["arrival_date"] = pd.to_datetime(df["arrival_date"])

    logging.info(f"Loaded {len(df)} rows")

    return df


# =====================================================
# REMOVE DUPLICATES
# =====================================================

def remove_duplicates(df):

    before = len(df)

    df = df.drop_duplicates(
        subset=[
            "arrival_date",
            "market",
            "commodity",
            "variety"
        ]
    )

    removed = before - len(df)

    logging.info(f"Duplicate rows removed : {removed}")

    print(f"Duplicate rows removed : {removed}")

    return df, removed


# =====================================================
# PRICE VALIDATION
# =====================================================

def validate_prices(df):

    invalid = df[
        (df["modal_price"] < df["min_price"]) |
        (df["modal_price"] > df["max_price"])
    ]

    invalid.to_csv(
        OUTPUT_FOLDER / "invalid_price_records.csv",
        index=False
    )

    logging.info(f"Invalid price rows : {len(invalid)}")

    return invalid


# =====================================================
# OUTLIER DETECTION
# =====================================================

def detect_outliers(df):

    q1 = df["modal_price"].quantile(0.25)
    q3 = df["modal_price"].quantile(0.75)

    iqr = q3 - q1

    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr

    outliers = df[
        (df["modal_price"] < lower) |
        (df["modal_price"] > upper)
    ]

    outliers.to_csv(
        OUTPUT_FOLDER / "outlier_records.csv",
        index=False
    )

    logging.info(f"Outliers detected : {len(outliers)}")

    return outliers


# =====================================================
# RAPIDFUZZ STANDARDIZATION
# =====================================================

def standardize_market_names(df, threshold=92):

    unique_markets = sorted(df["market"].unique())

    canonical = []
    mapping = []

    replacement = {}

    for market in unique_markets:

        if len(canonical) == 0:

            canonical.append(market)

            replacement[market] = market

            mapping.append(
                [market, market, 100]
            )

            continue

        match = process.extractOne(
            market,
            canonical,
            scorer=fuzz.token_sort_ratio
        )

        if match and match[1] >= threshold:

            replacement[market] = match[0]

            mapping.append(
                [market, match[0], round(match[1], 2)]
            )

        else:

            canonical.append(market)

            replacement[market] = market

            mapping.append(
                [market, market, 100]
            )

    lookup = pd.DataFrame(
        mapping,
        columns=[
            "raw_market",
            "standard_market",
            "similarity_score"
        ]
    )

    lookup.to_csv(
        LOOKUP_FOLDER / "market_lookup.csv",
        index=False
    )

    df["market"] = df["market"].map(replacement)

    logging.info("Market names standardized")

    return df


# =====================================================
# DATA QUALITY REPORT
# =====================================================

def quality_report(
        df,
        duplicates_removed,
        invalid,
        outliers
):

    total_rows = len(df)

    report = {

        "Rows": total_rows,

        "States": df["state"].nunique(),

        "Districts": df["district"].nunique(),

        "Markets": df["market"].nunique(),

        "Commodities": df["commodity"].nunique(),

        "Duplicate Rows Removed":
            duplicates_removed,

        "Missing Values":
            int(df.isnull().sum().sum()),

        "Missing Percentage":
            round(
                (
                    df.isnull().sum().sum()
                    /
                    (len(df) * len(df.columns))
                ) * 100,
                2
            ),

        "Invalid Price Records":
            len(invalid),

        "Invalid Price Percentage":
            round(
                len(invalid) / total_rows * 100,
                2
            ),

        "Outliers":
            len(outliers),

        "Outlier Percentage":
            round(
                len(outliers) / total_rows * 100,
                2
            ),
    }

    report_df = pd.DataFrame(
        report.items(),
        columns=[
            "Metric",
            "Value"
        ]
    )

    report_df.to_csv(
        OUTPUT_FOLDER / "data_quality_report.csv",
        index=False
    )

    print("\n")
    print("=" * 60)
    print("DATA QUALITY REPORT")
    print("=" * 60)

    print(report_df)

    logging.info("Quality report generated")


# =====================================================
# SAVE CLEAN DATA
# =====================================================

def save_clean_data(df):

    df.to_csv(
        OUTPUT_FOLDER / "clean_prices.csv",
        index=False
    )

    logging.info("Clean dataset saved")


# =====================================================
# MAIN
# =====================================================

def main():

    df = load_data()

    df, duplicates_removed = remove_duplicates(df)

    invalid = validate_prices(df)

    outliers = detect_outliers(df)

    df = standardize_market_names(df)

    quality_report(
        df,
        duplicates_removed,
        invalid,
        outliers
    )

    save_clean_data(df)

    print("\nCleaning Pipeline Completed Successfully!")

    print("\nFiles Generated:")

    print(" clean_prices.csv")
    print(" data_quality_report.csv")
    print(" invalid_price_records.csv")
    print(" outlier_records.csv")
    print(" market_lookup.csv")
    print(" cleaning.log")


if __name__ == "__main__":
    main()
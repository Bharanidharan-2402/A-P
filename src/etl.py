from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
INPUT_FILE = DATA_DIR / "advertising_promotion_data.xlsx"
OUTPUT_EXCEL = DATA_DIR / "transformed_data.xlsx"
OUTPUT_JSON = DATA_DIR / "dashboard_data.json"

REQUIRED_METRICS = [
    "Advertising & Promotion Local",
    "Advertising & Promotion Central",
    "Total Sales",
]

def clean_text(series):
    """Trim whitespace, including non-breaking spaces, without changing case."""
    return series.astype("string").str.replace("\u00a0", " ", regex=False).str.strip()

def load_workbook(path):
    """Extract all four source sheets."""
    sheets = pd.read_excel(
        path,
        sheet_name=["transactions", "products", "currencies", "markets"]
    )
    return sheets["transactions"], sheets["products"], sheets["currencies"], sheets["markets"]

def normalize_sources(transactions, products, currencies, markets):
    """Normalize text fields and remove confirmed duplicate transaction IDs."""
    for df in (transactions, products, currencies, markets):
        for col in df.select_dtypes(include=["object", "string"]).columns:
            df[col] = clean_text(df[col])

    transactions["metric_name"] = clean_text(transactions["metric_name"])
    transactions["business_indicator"] = clean_text(
        transactions["business_indicator"]
    ).str.upper()
    transactions["business_code"] = clean_text(
        transactions["business_code"]
    ).str.upper()
    transactions["currency_description"] = clean_text(
        transactions["currency_description"]
    ).str.upper()
    currencies["currency_description"] = clean_text(
        currencies["currency_description"]
    ).str.upper()

    # The source workbook has repeated transaction IDs; inspection confirmed
    # all 28 repeated IDs have identical rows. Keep one copy of each.
    duplicate_rows = int(transactions.duplicated(subset=["transaction_id"]).sum())
    transactions = transactions.drop_duplicates(
        subset=["transaction_id"], keep="first"
    ).copy()

    # Normalize the Central metric's non-breaking/trailing whitespace.
    transactions["metric_name"] = transactions["metric_name"].str.strip()

    return transactions, products, currencies, markets, duplicate_rows

def transform_transactions(transactions, products, currencies, markets):
    """Join reference data, assign markets, and convert local amounts to EUR."""
    df = transactions.merge(
        products,
        on="product_unit_code",
        how="left",
        validate="many_to_one",
        indicator="product_merge"
    )

    df = df.merge(
        currencies,
        on="currency_description",
        how="left",
        validate="many_to_one",
        indicator="currency_merge"
    )

    # Market aliases found in the workbook; canonical names come from markets.
    market_lookup = {}
    for _, row in markets.iterrows():
        market_lookup[str(row["market_short_name"]).strip().upper()] = row["market_name"]
        market_lookup[str(row["market_name"]).strip().upper()] = row["market_name"]

    aliases = {
        "WE": "WE", "GR": "GR", "GRC": "GRC",
        "CEE": "CEE", "NAM": "NAM"
    }
    df["market_name_clean"] = clean_text(df["market_name"]).str.upper()
    df["business_indicator_clean"] = clean_text(
        df["business_indicator"]
    ).str.upper()
    df["business_code_clean"] = clean_text(df["business_code"]).str.upper()

    is_business = (
        df["business_indicator_clean"].eq("Y")
        | df["business_code_clean"].eq("NON")
    )
    df["assigned_market"] = df["market_name_clean"].map(market_lookup)
    df.loc[is_business, "assigned_market"] = "Business"

    # Use the exchange-rate convention from the brief:
    # local currency per EUR, so EUR = local amount / rate.
    rate_valid = df["local_currency_per_eur"].notna() & (
        df["local_currency_per_eur"] != 0
    )
    df["actual_amount_eur"] = (
        df["actual_amount_local_currency"] / df["local_currency_per_eur"]
    )
    df["budget_amount_eur"] = (
        df["budget_amount_local_currency"] / df["local_currency_per_eur"]
    )
    df.loc[~rate_valid, ["actual_amount_eur", "budget_amount_eur"]] = pd.NA

    df["product_mapping_ok"] = df["product_unit_name"].notna()
    df["currency_mapping_ok"] = df["local_currency_per_eur"].notna()
    df["market_mapping_ok"] = df["assigned_market"].notna()

    return df

def aggregate_business_data(df):
    """Aggregate metrics at product-country-market-month level."""
    keys = [
        "assigned_market",
        "country_code",
        "country_name",
        "product_unit_code",
        "product_unit_name",
        "month",
    ]

    # Other Selling Expenses is deliberately excluded from the A&P analysis.
    relevant = df[df["metric_name"].isin(REQUIRED_METRICS)].copy()

    grouped = relevant.groupby(keys + ["metric_name"], dropna=False).agg(
        actual_eur=("actual_amount_eur", lambda s: s.sum(min_count=1)),
        budget_eur=("budget_amount_eur", lambda s: s.sum(min_count=1)),
        actual_missing_count=("actual_amount_eur", lambda s: int(s.isna().sum())),
        budget_missing_count=("budget_amount_eur", lambda s: int(s.isna().sum())),
        source_rows=("transaction_id", "count"),
    ).reset_index()

    # Pivot actuals, budgets and missing-value counts into separate columns.
    actual = grouped.pivot(index=keys, columns="metric_name", values="actual_eur")
    actual.columns = [f"actual__{c}" for c in actual.columns]
    budget = grouped.pivot(index=keys, columns="metric_name", values="budget_eur")
    budget.columns = [f"budget__{c}" for c in budget.columns]
    actual_missing = grouped.pivot(
        index=keys, columns="metric_name", values="actual_missing_count"
    )
    actual_missing.columns = [f"actual_missing__{c}" for c in actual_missing.columns]
    budget_missing = grouped.pivot(
        index=keys, columns="metric_name", values="budget_missing_count"
    )
    budget_missing.columns = [f"budget_missing__{c}" for c in budget_missing.columns]

    result = pd.concat(
        [actual, budget, actual_missing, budget_missing], axis=1
    ).reset_index()

    required_columns = []
    for metric in REQUIRED_METRICS:
        required_columns += [
            f"actual__{metric}", f"budget__{metric}",
            f"actual_missing__{metric}", f"budget_missing__{metric}"
        ]

    for col in required_columns:
        if col not in result.columns:
            result[col] = pd.NA

    amount_cols = [
        f"actual__{m}" for m in REQUIRED_METRICS
    ] + [f"budget__{m}" for m in REQUIRED_METRICS]
    missing_cols = [
        f"actual_missing__{m}" for m in REQUIRED_METRICS
    ] + [f"budget_missing__{m}" for m in REQUIRED_METRICS]

    # A group is complete only when all six metric totals exist and none of
    # their source amount cells were missing. Do not silently treat nulls as 0.
    result["is_complete"] = (
        result[amount_cols].notna().all(axis=1)
        & result[missing_cols].fillna(0).eq(0).all(axis=1)
    )

    local = "Advertising & Promotion Local"
    central = "Advertising & Promotion Central"
    sales = "Total Sales"

    # Expense values are stored as negatives in this source workbook.
    # Negate the sum to express spending as a positive business amount.
    result["actual_ap_spend_eur"] = -(
        result[f"actual__{local}"] + result[f"actual__{central}"]
    )
    result["budget_ap_spend_eur"] = -(
        result[f"budget__{local}"] + result[f"budget__{central}"]
    )
    result["actual_sales_eur"] = result[f"actual__{sales}"]
    result["budget_sales_eur"] = result[f"budget__{sales}"]

    result["calculation_status"] = "INCOMPLETE_SOURCE_DATA"
    valid = (
        result["is_complete"]
        & result["budget_sales_eur"].notna()
        & result["budget_sales_eur"].ne(0)
    )

    result["expected_spend_eur"] = pd.NA
    result["real_overspend_eur"] = pd.NA
    result.loc[valid, "expected_spend_eur"] = (
        result.loc[valid, "budget_ap_spend_eur"]
        * result.loc[valid, "actual_sales_eur"]
        / result.loc[valid, "budget_sales_eur"]
    )
    result.loc[valid, "real_overspend_eur"] = (
        result.loc[valid, "actual_ap_spend_eur"]
        - result.loc[valid, "expected_spend_eur"]
    )
    result.loc[valid, "calculation_status"] = "OK"
    result.loc[
        result["is_complete"] & result["budget_sales_eur"].eq(0),
        "calculation_status"
    ] = "ZERO_BUDGET_SALES"

    return result

def build_quality_report(raw, clean, transformed, aggregated, duplicate_rows):
    return {
        "source_transaction_rows": int(len(raw)),
        "rows_after_duplicate_removal": int(len(clean)),
        "duplicate_transaction_rows_removed": int(duplicate_rows),
        "missing_actual_amount_cells": int(
            clean["actual_amount_local_currency"].isna().sum()
        ),
        "missing_budget_amount_cells": int(
            clean["budget_amount_local_currency"].isna().sum()
        ),
        "unmapped_product_rows": int((~transformed["product_mapping_ok"]).sum()),
        "unmapped_currency_rows": int((~transformed["currency_mapping_ok"]).sum()),
        "unmapped_market_rows": int((~transformed["market_mapping_ok"]).sum()),
        "aggregated_product_country_month_groups": int(len(aggregated)),
        "complete_groups": int(aggregated["is_complete"].sum()),
        "incomplete_groups": int((~aggregated["is_complete"]).sum()),
        "groups_with_calculated_overspend": int(
            aggregated["calculation_status"].eq("OK").sum()
        ),
    }

def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input workbook not found: {INPUT_FILE}\n"
            "Place advertising_promotion_data.xlsx inside the data folder."
        )

    raw_tx, products, currencies, markets = load_workbook(INPUT_FILE)
    clean_tx, products, currencies, markets, duplicate_rows = normalize_sources(
        raw_tx.copy(), products.copy(), currencies.copy(), markets.copy()
    )

    transformed = transform_transactions(
        clean_tx, products, currencies, markets
    )
    aggregated = aggregate_business_data(transformed)

    quality = build_quality_report(
        raw_tx, clean_tx, transformed, aggregated, duplicate_rows
    )

    DATA_DIR.mkdir(exist_ok=True)
    with pd.ExcelWriter(OUTPUT_EXCEL, engine="openpyxl") as writer:
        transformed.to_excel(writer, sheet_name="cleaned_transactions", index=False)
        aggregated.to_excel(writer, sheet_name="aggregated_analysis", index=False)
        pd.DataFrame([quality]).to_excel(
            writer, sheet_name="data_quality", index=False
        )

    # JSON contains only rows with valid calculations; incomplete rows remain
    # available in the transformed Excel for auditing.
    dashboard = aggregated[
        aggregated["calculation_status"].eq("OK")
    ].copy()
    dashboard = dashboard.where(pd.notna(dashboard), None)

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(
            {
                "metadata": {
                    "currency": "EUR",
                    "grain": "market + country + product + month",
                    "calculation": (
                        "actual_ap_spend_eur - "
                        "(budget_ap_spend_eur * actual_sales_eur / budget_sales_eur)"
                    ),
                },
                "data_quality": quality,
                "records": dashboard.to_dict(orient="records"),
            },
            f,
            ensure_ascii=False,
            indent=2,
            default=str,
        )

    print("\nETL completed.")
    print(json.dumps(quality, indent=2))
    print(f"\nExcel output: {OUTPUT_EXCEL}")
    print(f"JSON output:  {OUTPUT_JSON}")

if __name__ == "__main__":
    main()

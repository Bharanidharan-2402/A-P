from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
INPUT_EXCEL = DATA_DIR / "transformed_data.xlsx"
DASHBOARD_JSON = DATA_DIR / "dashboard_data.json"

GROUP_KEYS = [
    "assigned_market",
    "country_code",
    "country_name",
    "product_unit_code",
    "product_unit_name",
]

def robust_z_score(values):
    """Return robust Z-scores using median and MAD; return NaN if MAD is zero."""
    values = pd.to_numeric(values, errors="coerce").astype(float)
    median = values.median()
    mad = (values - median).abs().median()
    if pd.isna(mad) or mad == 0:
        return pd.Series(np.nan, index=values.index)
    return 0.6745 * (values - median) / mad

def add_market_outlier_statistics(pair_totals):
    """Flag unusual annual pair totals among complete-year pairs in each market."""
    result = pair_totals.copy()
    numeric_columns = [
        "market_q1_eur", "market_q3_eur", "market_iqr_eur",
        "market_lower_fence_eur", "market_upper_fence_eur", "market_robust_z"
    ]
    for col in numeric_columns:
        result[col] = np.nan
    for col in [
        "iqr_high_outlier", "iqr_low_outlier",
        "robust_z_high_outlier", "robust_z_low_outlier", "statistical_flag"
    ]:
        result[col] = False
    result["statistical_evidence"] = "Not assessed: fewer than 12 valid months"

    for market, group in result[result["ranking_eligible"]].groupby(
        "assigned_market", dropna=False
    ):
        idx = group.index
        values = group["annual_real_overspend_eur"].astype(float)
        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        z = robust_z_score(values)

        result.loc[idx, "market_q1_eur"] = q1
        result.loc[idx, "market_q3_eur"] = q3
        result.loc[idx, "market_iqr_eur"] = iqr
        result.loc[idx, "market_lower_fence_eur"] = lower
        result.loc[idx, "market_upper_fence_eur"] = upper
        result.loc[idx, "market_robust_z"] = z
        result.loc[idx, "iqr_high_outlier"] = values > upper
        result.loc[idx, "iqr_low_outlier"] = values < lower
        result.loc[idx, "robust_z_high_outlier"] = z > 3.5
        result.loc[idx, "robust_z_low_outlier"] = z < -3.5
        result.loc[idx, "statistical_flag"] = (
            (values > upper) | (z > 3.5)
        )
        evidence = np.select(
            [
                (values > upper) & (z > 3.5),
                values > upper,
                z > 3.5,
                values < lower,
            ],
            [
                "High outlier by IQR and robust Z-score",
                "High outlier by IQR",
                "High outlier by robust Z-score",
                "Low outlier by IQR",
            ],
            default="Within market distribution",
        )
        result.loc[idx, "statistical_evidence"] = evidence

    return result

def build_pair_totals(aggregated):
    """Create annual product-country totals; require all 12 months to be valid."""
    valid = aggregated[
        aggregated["calculation_status"].eq("OK")
    ].copy()

    pair_totals = valid.groupby(GROUP_KEYS, dropna=False).agg(
        annual_actual_ap_spend_eur=("actual_ap_spend_eur", "sum"),
        annual_budget_ap_spend_eur=("budget_ap_spend_eur", "sum"),
        annual_actual_sales_eur=("actual_sales_eur", "sum"),
        annual_budget_sales_eur=("budget_sales_eur", "sum"),
        annual_expected_spend_eur=("expected_spend_eur", "sum"),
        annual_real_overspend_eur=("real_overspend_eur", "sum"),
        valid_months=("month", "nunique"),
    ).reset_index()

    # Only compare complete 12-month pairs to avoid unfairly ranking partial years.
    pair_totals["ranking_eligible"] = pair_totals["valid_months"].eq(12)
    pair_totals["annual_deviation_pct"] = np.where(
        pair_totals["annual_expected_spend_eur"].ne(0),
        100 * pair_totals["annual_real_overspend_eur"]
        / pair_totals["annual_expected_spend_eur"],
        np.nan,
    )
    return pair_totals

def build_monthly_anomalies(aggregated):
    """Detect unusually high/low months within each product-country time series."""
    valid = aggregated[
        aggregated["calculation_status"].eq("OK")
    ].copy()

    output = []
    for _, group in valid.groupby(GROUP_KEYS, dropna=False):
        group = group.sort_values("month").copy()
        values = group["real_overspend_eur"].astype(float)

        # Monthly series are short (normally 12 observations), so these flags
        # are investigation signals, not proof of a business cause.
        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        z = robust_z_score(values)

        group["series_q1_eur"] = q1
        group["series_q3_eur"] = q3
        group["series_iqr_eur"] = iqr
        group["series_lower_fence_eur"] = lower
        group["series_upper_fence_eur"] = upper
        group["series_robust_z"] = z
        group["monthly_high_outlier"] = (
            (values > upper) | (z > 3.5)
        )
        group["monthly_low_outlier"] = (
            (values < lower) | (z < -3.5)
        )
        output.append(group)

    if not output:
        return pd.DataFrame()
    return pd.concat(output, ignore_index=True)

def build_market_rankings(pair_stats):
    """Return top/bottom three annual pairs for each market."""
    eligible = pair_stats[pair_stats["ranking_eligible"]].copy()

    best = (
        eligible.sort_values(
            ["assigned_market", "annual_real_overspend_eur"],
            ascending=[True, True],
        )
        .groupby("assigned_market", group_keys=False)
        .head(3)
        .copy()
    )
    best["ranking_type"] = "Best"

    worst = (
        eligible.sort_values(
            ["assigned_market", "annual_real_overspend_eur"],
            ascending=[True, False],
        )
        .groupby("assigned_market", group_keys=False)
        .head(3)
        .copy()
    )
    worst["ranking_type"] = "Worst"

    rankings = pd.concat([best, worst], ignore_index=True)
    rankings = rankings.sort_values(
        ["assigned_market", "ranking_type", "annual_real_overspend_eur"],
        ascending=[True, True, True],
    )
    # Worst rankings must be ordered from largest overspend downwards.
    worst_rows = rankings[rankings["ranking_type"].eq("Worst")].sort_values(
        ["assigned_market", "annual_real_overspend_eur"],
        ascending=[True, False],
    )
    best_rows = rankings[rankings["ranking_type"].eq("Best")]
    rankings = pd.concat([best_rows, worst_rows], ignore_index=True)
    rankings["rank_within_type"] = (
        rankings.groupby(["assigned_market", "ranking_type"]).cumcount() + 1
    )
    return rankings.sort_values(
        ["assigned_market", "ranking_type", "rank_within_type"]
    )

def build_commentary(pair_stats):
    """Create transparent, rule-based commentary from calculated evidence."""
    rows = []
    for _, row in pair_stats.iterrows():
        amount = row["annual_real_overspend_eur"]
        if amount > 0:
            direction = "above"
            meaning = "spending exceeded the sales-adjusted allowance"
            action = "Review campaign allocation and sales contribution before changing future budgets."
        elif amount < 0:
            direction = "below"
            meaning = "spending was below the sales-adjusted allowance"
            action = "Review whether the available budget could support additional high-performing campaigns."
        else:
            direction = "at"
            meaning = "spending matched the sales-adjusted allowance"
            action = "Continue monitoring performance against the sales-adjusted allowance."

        evidence = row.get("statistical_evidence", "Not assessed")
        if bool(row.get("statistical_flag", False)):
            strength = "The annual deviation is statistically unusual within its market."
        else:
            strength = "The annual deviation was not flagged as a high statistical outlier within its market."

        rows.append({
            **{key: row[key] for key in GROUP_KEYS},
            "annual_real_overspend_eur": float(amount),
            "commentary": (
                f"{row['product_unit_name']} in {row['country_name']} recorded "
                f"€{abs(amount):,.2f} {direction} its sales-adjusted allowance; "
                f"{meaning}. {strength} Statistical assessment: {evidence}."
            ),
            "recommended_action": action,
            "statistical_evidence": evidence,
        })
    return pd.DataFrame(rows)

def run_statistics():
    if not INPUT_EXCEL.exists():
        raise FileNotFoundError(
            f"Cannot find {INPUT_EXCEL}. Run the ETL module first."
        )

    aggregated = pd.read_excel(
        INPUT_EXCEL, sheet_name="aggregated_analysis"
    )

    pair_totals = build_pair_totals(aggregated)
    pair_stats = add_market_outlier_statistics(pair_totals)

    # Only 12-month complete pairs are eligible for the official rankings.
    eligible_stats = pair_stats[pair_stats["ranking_eligible"]].copy()
    rankings = build_market_rankings(pair_stats)
    monthly = build_monthly_anomalies(aggregated)
    commentary = build_commentary(eligible_stats)

    # Update the JSON consumed by the React dashboard.
    with open(DASHBOARD_JSON, "r", encoding="utf-8") as f:
        dashboard = json.load(f)

    def records(df):
        safe = df.replace({np.nan: None})
        return json.loads(safe.to_json(orient="records", date_format="iso"))

    dashboard["statistics"] = {
        "methodology": {
            "annual_comparison": "Product-country annual real overspend within each market",
            "market_outlier_methods": ["IQR 1.5x fence", "Robust Z-score > 3.5"],
            "monthly_outlier_methods": ["IQR 1.5x fence", "Robust Z-score > 3.5"],
            "ranking_rule": "Lowest annual real overspend = best; highest = worst",
            "ranking_eligibility": "Exactly 12 valid months",
            "interpretation": "Statistical flags are investigation signals, not proof of cause."
        },
        "pair_totals": records(pair_stats),
        "market_rankings": records(rankings),
        "monthly_anomalies": records(
            monthly[monthly["monthly_high_outlier"] | monthly["monthly_low_outlier"]]
        ),
        "commentary": records(commentary),
    }

    with open(DASHBOARD_JSON, "w", encoding="utf-8") as f:
        json.dump(dashboard, f, ensure_ascii=False, indent=2)

    # Write statistical outputs as additional sheets without overwriting ETL sheets.
    with pd.ExcelWriter(
        INPUT_EXCEL, engine="openpyxl", mode="a", if_sheet_exists="replace"
    ) as writer:
        pair_stats.to_excel(writer, sheet_name="pair_statistics", index=False)
        rankings.to_excel(writer, sheet_name="market_rankings", index=False)
        monthly.to_excel(writer, sheet_name="monthly_anomalies", index=False)
        commentary.to_excel(writer, sheet_name="commentary", index=False)

    print("Statistical analysis completed.")
    print(f"Product-country pairs: {len(pair_stats)}")
    print(f"Pairs eligible for 12-month rankings: {int(pair_stats['ranking_eligible'].sum())}")
    print(f"Markets represented: {pair_stats['assigned_market'].nunique()}")
    print(f"Monthly anomaly rows: {int((monthly['monthly_high_outlier'] | monthly['monthly_low_outlier']).sum())}")
    print(f"Dashboard JSON updated: {DASHBOARD_JSON}")
    print(f"Statistical sheets added to: {INPUT_EXCEL}")

if __name__ == "__main__":
    run_statistics()

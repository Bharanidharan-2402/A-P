from pathlib import Path
import json
import math

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_EXCEL = DATA_DIR / "transformed_data.xlsx"
DASHBOARD_JSON = DATA_DIR / "dashboard_data.json"

PAIR_KEYS = [
    "assigned_market",
    "country_code",
    "country_name",
    "product_unit_code",
    "product_unit_name",
]
OUTLIER_FLAGS = [
    "iqr_high_outlier",
    "iqr_low_outlier",
    "robust_z_high_outlier",
    "robust_z_low_outlier",
]


def _require_columns(frame, columns, label):
    missing = sorted(set(columns) - set(frame.columns))
    if missing:
        raise ValueError(f"{label} is missing required columns: {missing}")


def _number(value, label, allow_missing=False):
    if pd.isna(value):
        if allow_missing:
            return None
        raise ValueError(f"Missing numeric value for {label}.")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"Non-finite numeric value for {label}: {value}")
    return result


def _flag(value):
    return False if pd.isna(value) else bool(value)


def _pair_key(row):
    return (
        str(row["assigned_market"]),
        str(row["country_code"]),
        str(row["product_unit_code"]),
    )


def _statistical_assessment(row):
    if not _flag(row["ranking_eligible"]):
        return {
            "classification": "Not assessed",
            "evidence": "Not assessed: fewer than 12 valid months",
            "methods": [],
            "outlier": False,
            "high_outlier": False,
        }

    flags = {name: _flag(row[name]) for name in OUTLIER_FLAGS}
    high = flags["iqr_high_outlier"] or flags["robust_z_high_outlier"]
    low = flags["iqr_low_outlier"] or flags["robust_z_low_outlier"]
    methods = []
    if flags["iqr_high_outlier"] or flags["iqr_low_outlier"]:
        methods.append("IQR")
    if flags["robust_z_high_outlier"] or flags["robust_z_low_outlier"]:
        methods.append("Robust Z-score")

    if high and low:
        classification = "Statistical outlier (mixed direction)"
        direction = "statistical outlier"
    elif high:
        classification = "High statistical outlier"
        direction = "high statistical outlier"
    elif low:
        classification = "Low statistical outlier"
        direction = "low statistical outlier"
    else:
        classification = "Normal deviation"
        direction = "no outlier detected"

    evidence = (
        f"{direction} by {' and '.join(methods)}"
        if methods
        else "No outlier detected by IQR or Robust Z-score"
    )
    return {
        "classification": classification,
        "evidence": evidence,
        "methods": methods,
        "outlier": high or low,
        "high_outlier": high,
    }


def load_statistical_results():
    """Load Module 2 results and the existing dashboard JSON."""
    if not OUTPUT_EXCEL.exists():
        raise FileNotFoundError(
            f"Cannot find {OUTPUT_EXCEL}. Run ETL and statistical analysis first."
        )
    if not DASHBOARD_JSON.exists():
        raise FileNotFoundError(
            f"Cannot find {DASHBOARD_JSON}. Run ETL and statistical analysis first."
        )

    pair_stats = pd.read_excel(OUTPUT_EXCEL, sheet_name="pair_statistics")
    rankings = pd.read_excel(OUTPUT_EXCEL, sheet_name="market_rankings")
    monthly = pd.read_excel(OUTPUT_EXCEL, sheet_name="monthly_anomalies")
    with open(DASHBOARD_JSON, "r", encoding="utf-8") as file:
        dashboard = json.load(file)

    _require_columns(
        pair_stats,
        PAIR_KEYS + [
            "annual_actual_ap_spend_eur",
            "annual_budget_ap_spend_eur",
            "annual_actual_sales_eur",
            "annual_budget_sales_eur",
            "annual_expected_spend_eur",
            "annual_real_overspend_eur",
            "valid_months",
            "ranking_eligible",
            "annual_deviation_pct",
            "statistical_evidence",
        ] + OUTLIER_FLAGS,
        "pair_statistics",
    )
    _require_columns(
        rankings, PAIR_KEYS + ["ranking_type", "rank_within_type"],
        "market_rankings",
    )
    _require_columns(
        monthly,
        PAIR_KEYS + ["monthly_high_outlier", "monthly_low_outlier"],
        "monthly_anomalies",
    )
    if not isinstance(dashboard, dict):
        raise ValueError("dashboard_data.json must contain a JSON object.")
    return pair_stats, rankings, monthly, dashboard


def generate_pair_commentary(pair_stats, monthly):
    """Create pair-level text and evidence from Module 2's calculated results."""
    monthly_counts = {}
    if not monthly.empty:
        for key, group in monthly.groupby(PAIR_KEYS, dropna=False):
            if not isinstance(key, tuple):
                key = (key,)
            monthly_counts[tuple(str(value) for value in key)] = {
                "high": int(
                    group["monthly_high_outlier"].fillna(False).astype(bool).sum()
                ),
                "low": int(
                    group["monthly_low_outlier"].fillna(False).astype(bool).sum()
                ),
            }

    rows = []
    for _, row in pair_stats.iterrows():
        key = _pair_key(row)
        for column in PAIR_KEYS:
            value = row[column]
            if pd.isna(value) or not str(value).strip():
                raise ValueError(f"Missing {column} for product-country pair {key}.")

        valid_months = int(_number(row["valid_months"], "valid_months"))
        eligible = _flag(row["ranking_eligible"])
        if eligible != (valid_months == 12):
            raise ValueError(f"Inconsistent annual eligibility for pair {key}.")

        actual = _number(
            row["annual_actual_ap_spend_eur"], "annual_actual_ap_spend_eur"
        )
        budget = _number(
            row["annual_budget_ap_spend_eur"], "annual_budget_ap_spend_eur"
        )
        allowance = _number(
            row["annual_expected_spend_eur"], "annual_expected_spend_eur"
        )
        overspend = _number(
            row["annual_real_overspend_eur"], "annual_real_overspend_eur"
        )
        actual_sales = _number(
            row["annual_actual_sales_eur"], "annual_actual_sales_eur"
        )
        budget_sales = _number(
            row["annual_budget_sales_eur"], "annual_budget_sales_eur"
        )
        deviation_pct = (
            _number(row["annual_deviation_pct"], "annual_deviation_pct")
            if allowance != 0
            else None
        )
        assessment = _statistical_assessment(row)
        source_evidence = row["statistical_evidence"]
        if eligible and (
            pd.isna(source_evidence) or not str(source_evidence).strip()
        ):
            raise ValueError(f"Missing statistical evidence for pair {key}.")
        flags = monthly_counts.get(
            tuple(str(row[column]) for column in PAIR_KEYS),
            {"high": 0, "low": 0},
        )
        if overspend > 0:
            direction = "Positive real overspend"
            interpretation = "spending exceeded the sales-adjusted allowance"
        elif overspend < 0:
            direction = "Negative real overspend"
            interpretation = "spending was below the sales-adjusted allowance"
        else:
            direction = "No real overspend"
            interpretation = "spending matched the sales-adjusted allowance"

        if eligible:
            period_label = "Full year (12 valid months)"
            deviation_text = (
                f" ({deviation_pct:.1f}%)"
                if deviation_pct is not None
                else " (deviation percentage unavailable: allowance is zero)"
            )
            text = (
                f"{row['product_unit_name']} in {row['country_name']} "
                f"({row['assigned_market']}) recorded €{actual:,.2f} in annual "
                f"A&P spend against a €{allowance:,.2f} sales-adjusted allowance. "
                f"Real overspend was €{overspend:,.2f}{deviation_text}; "
                f"{interpretation}. Statistical assessment: "
                f"{assessment['evidence']}."
            )
        else:
            period_label = f"Partial year ({valid_months} valid months)"
            text = (
                f"{row['product_unit_name']} in {row['country_name']} "
                f"({row['assigned_market']}) recorded €{actual:,.2f} in A&P spend "
                f"against a €{allowance:,.2f} sales-adjusted allowance over "
                f"{valid_months} valid months. Real overspend was €{overspend:,.2f}. "
                "This is a partial-year observation; annual comparison and "
                "statistical assessment are not available."
            )

        rows.append({
            **{column: row[column] for column in PAIR_KEYS},
            "period_label": period_label,
            "valid_months": valid_months,
            "ranking_eligible": eligible,
            "observed_period_actual_ap_spend_eur": actual,
            "observed_period_budget_ap_spend_eur": budget,
            "observed_period_sales_adjusted_allowance_eur": allowance,
            "observed_period_real_overspend_eur": overspend,
            "observed_period_deviation_pct": deviation_pct,
            "annual_actual_ap_spend_eur": actual if eligible else None,
            "annual_budget_ap_spend_eur": budget if eligible else None,
            "annual_sales_adjusted_allowance_eur": allowance if eligible else None,
            "annual_real_overspend_eur": overspend if eligible else None,
            "annual_deviation_pct": deviation_pct if eligible else None,
            "annual_actual_sales_eur": actual_sales if eligible else None,
            "annual_budget_sales_eur": budget_sales if eligible else None,
            "financial_direction": direction,
            "statistical_classification": assessment["classification"],
            "statistical_evidence": assessment["evidence"],
            "source_statistical_evidence": (
                str(source_evidence) if not pd.isna(source_evidence) else None
            ),
            "statistical_methods": assessment["methods"],
            "statistical_outlier": assessment["outlier"],
            "high_statistical_outlier": assessment["high_outlier"],
            "monthly_high_outlier_count": flags["high"],
            "monthly_low_outlier_count": flags["low"],
            "commentary": text,
        })

    result = pd.DataFrame(rows)
    if result.duplicated(PAIR_KEYS).any():
        raise ValueError("Duplicate pair commentary records were generated.")
    return result


def _recommendations_for_pair(row):
    overspend = row["observed_period_real_overspend_eur"]
    recommendations = []
    if row["ranking_eligible"] and overspend > 0:
        if row["high_statistical_outlier"]:
            rule = "positive_high_outlier"
            priority = "high"
            action = (
                "Investigate the spending pattern, review campaign allocation, "
                "and assess whether expenditure is supported by sales performance."
            )
        else:
            rule = "positive_not_high_outlier"
            priority = "medium"
            action = (
                "Monitor the positive deviation and review its sales support; "
                "it was not classified as a high statistical outlier."
            )
        recommendations.append({
            "rule": rule,
            "priority": priority,
            "action": action,
            "evidence": row["statistical_evidence"],
        })
    elif row["ranking_eligible"] and overspend < 0:
        sales_at_or_above_budget = (
            row["annual_actual_sales_eur"] >= row["annual_budget_sales_eur"]
        )
        if sales_at_or_above_budget:
            rule = "negative_deviation_sales_at_or_above_budget"
            action = (
                "Review whether additional investment could be justified by the "
                "sales result; do not increase the budget without further evaluation."
            )
        else:
            rule = "negative_deviation_sales_below_budget"
            action = (
                "Review whether budget assumptions and sales forecasts reflect "
                "business requirements; below-allowance spend alone does not "
                "establish ROI."
            )
        recommendations.append({
            "rule": rule,
            "priority": "review",
            "action": action,
            "evidence": (
                f"Real overspend €{overspend:,.2f}; actual sales "
                f"€{row['annual_actual_sales_eur']:,.2f} versus budget sales "
                f"€{row['annual_budget_sales_eur']:,.2f}."
            ),
        })
    elif not row["ranking_eligible"] and overspend > 0:
        recommendations.append({
            "rule": "partial_year_positive_deviation",
            "priority": "monitor",
            "action": (
                "Monitor the positive deviation and wait for complete-year "
                "coverage before making an annual comparison."
            ),
            "evidence": row["period_label"],
        })
    elif not row["ranking_eligible"] and overspend < 0:
        recommendations.append({
            "rule": "partial_year_negative_deviation",
            "priority": "monitor",
            "action": (
                "Review partial-period budget and sales assumptions; do not infer "
                "full-year performance from incomplete coverage."
            ),
            "evidence": row["period_label"],
        })

    if row["ranking_eligible"] and row["monthly_high_outlier_count"] >= 2:
        recommendations.append({
            "rule": "repeated_monthly_high_deviations",
            "priority": "high",
            "action": (
                "Investigate the recurring monthly high-deviation pattern and review "
                "the relevant product and market allocation."
            ),
            "evidence": (
                f"{row['monthly_high_outlier_count']} months were flagged as high "
                "outliers in the product-country time series."
            ),
        })
    return recommendations


def generate_strategic_recommendations(pair_commentaries):
    """Create targeted recommendations from calculated annual and monthly evidence."""
    rows = []
    for _, row in pair_commentaries.iterrows():
        for item in _recommendations_for_pair(row):
            rows.append({
                **{column: row[column] for column in PAIR_KEYS},
                "period_label": row["period_label"],
                "rule": item["rule"],
                "priority": item["priority"],
                "evidence": item["evidence"],
                "recommended_action": item["action"],
            })
    return pd.DataFrame(
        rows,
        columns=PAIR_KEYS + [
            "period_label", "rule", "priority", "evidence", "recommended_action"
        ],
    )


def generate_market_rankings_commentary(rankings, pair_commentaries):
    """Add statistical context and recommendations to Module 2 rankings."""
    pair_by_key = {
        _pair_key(row): row for _, row in pair_commentaries.iterrows()
    }
    rows = []
    for _, ranking in rankings.iterrows():
        key = _pair_key(ranking)
        pair = pair_by_key.get(key)
        if pair is None or not pair["ranking_eligible"]:
            raise ValueError(f"Ranking refers to a missing or ineligible pair: {key}")
        ranking_type = str(ranking["ranking_type"])
        if ranking_type not in {"Best", "Worst"}:
            raise ValueError(f"Unexpected ranking type: {ranking_type}")
        actions = _recommendations_for_pair(pair)
        if actions:
            action = " ".join(item["action"] for item in actions)
        elif ranking_type == "Best":
            action = (
                "Continue monitoring sales and spend against the allowance; "
                "this ranking does not establish advertising ROI."
            )
        else:
            action = (
                "Review the deviation and sales support before changing future budgets."
            )
        rows.append({
            **{column: ranking[column] for column in PAIR_KEYS},
            "ranking_type": ranking_type,
            "rank_within_type": int(ranking["rank_within_type"]),
            "annual_real_overspend_eur": pair["annual_real_overspend_eur"],
            "annual_deviation_pct": pair["annual_deviation_pct"],
            "statistical_classification": pair["statistical_classification"],
            "statistical_evidence": pair["statistical_evidence"],
            "business_commentary": pair["commentary"],
            "recommended_action": action,
        })
    result = pd.DataFrame(rows)
    if not result.empty and result.duplicated(PAIR_KEYS + ["ranking_type"]).any():
        raise ValueError("Duplicate market ranking commentary rows were generated.")
    return result


def generate_market_summary(pair_commentaries, ranking_commentaries):
    """Aggregate market totals from complete-year pairs only."""
    summaries = []
    markets = sorted(pair_commentaries["assigned_market"].dropna().unique())
    for market in markets:
        all_pairs = pair_commentaries[
            pair_commentaries["assigned_market"].eq(market)
        ]
        eligible = all_pairs[all_pairs["ranking_eligible"]]
        market_rankings = ranking_commentaries[
            ranking_commentaries["assigned_market"].eq(market)
        ]
        best = market_rankings[
            market_rankings["ranking_type"].eq("Best")
        ].sort_values("rank_within_type")
        worst = market_rankings[
            market_rankings["ranking_type"].eq("Worst")
        ].sort_values("rank_within_type")

        if eligible.empty:
            actual = budget = allowance = overspend = None
            positive_count = negative_count = flagged_count = 0
            observation = (
                "No complete 12-month product-country pairs are available for "
                "comparable annual market totals."
            )
        else:
            actual = float(eligible["annual_actual_ap_spend_eur"].sum())
            budget = float(eligible["annual_budget_ap_spend_eur"].sum())
            allowance = float(
                eligible["annual_sales_adjusted_allowance_eur"].sum()
            )
            overspend = float(eligible["annual_real_overspend_eur"].sum())
            positive_count = int(eligible["annual_real_overspend_eur"].gt(0).sum())
            negative_count = int(eligible["annual_real_overspend_eur"].lt(0).sum())
            flagged_count = int(eligible["statistical_outlier"].sum())
            direction = "above" if overspend > 0 else "below" if overspend < 0 else "at"
            observation = (
                f"Across {len(eligible)} complete-year pairs, aggregate A&P spend "
                f"was €{actual:,.2f} against a €{allowance:,.2f} sales-adjusted "
                f"allowance, {direction} it by €{overspend:,.2f}. This does not "
                "establish advertising ROI or a causal explanation."
            )

        actions = market_rankings["recommended_action"].drop_duplicates().head(3)
        ranking_note = (
            f"Showing {len(best)} best and {len(worst)} worst performers from "
            f"{len(eligible)} eligible complete-year pairs."
        )
        if len(eligible) < 3:
            ranking_note += (
                " Fewer than three eligible pairs are available; all available "
                "pairs are shown."
            )
        summaries.append({
            "market": market,
            "complete_pair_count": int(len(eligible)),
            "partial_pair_count": int(len(all_pairs) - len(eligible)),
            "annual_actual_ap_spend_eur": actual,
            "annual_budget_ap_spend_eur": budget,
            "annual_sales_adjusted_allowance_eur": allowance,
            "annual_real_overspend_eur": overspend,
            "positive_deviation_pair_count": positive_count,
            "negative_deviation_pair_count": negative_count,
            "statistically_flagged_pair_count": flagged_count,
            "best_performers": [
                f"{row['product_unit_name']} — {row['country_name']}"
                for _, row in best.iterrows()
            ],
            "worst_performers": [
                f"{row['product_unit_name']} — {row['country_name']}"
                for _, row in worst.iterrows()
            ],
            "ranking_coverage_note": ranking_note,
            "overall_business_observation": observation,
            "strategic_recommendations": [str(action) for action in actions],
        })
    if len(summaries) != 6:
        raise ValueError(f"Expected six market summaries, found {len(summaries)}.")
    return pd.DataFrame(summaries)


def generate_executive_summary(market_summaries, pair_commentaries,
                               strategic_recommendations):
    """Build the company-level executive view from comparable annual results."""
    complete = pair_commentaries[pair_commentaries["ranking_eligible"]]
    if complete.empty:
        raise ValueError("No complete-year pairs are available for the executive summary.")
    markets = market_summaries.dropna(subset=["annual_real_overspend_eur"])
    if markets.empty:
        raise ValueError("No comparable market totals are available.")

    highest = markets.loc[markets["annual_real_overspend_eur"].idxmax()]
    favorable = markets.loc[markets["annual_real_overspend_eur"].idxmin()]
    investigation_pairs = complete[
        complete["high_statistical_outlier"]
        & complete["annual_real_overspend_eur"].gt(0)
    ].sort_values("annual_real_overspend_eur", ascending=False).head(5)
    investigations = [
        {
            "product": row["product_unit_name"],
            "country": row["country_name"],
            "market": row["assigned_market"],
            "annual_real_overspend_eur": row["annual_real_overspend_eur"],
            "statistical_evidence": row["statistical_evidence"],
        }
        for _, row in investigation_pairs.iterrows()
    ]
    priority_actions = (
        strategic_recommendations.loc[
            strategic_recommendations["priority"].eq("high"),
            "recommended_action",
        ].drop_duplicates().head(3).tolist()
        if not strategic_recommendations.empty
        else []
    )

    return {
        "coverage": {
            "complete_product_country_pairs": int(len(complete)),
            "markets": int(markets["market"].nunique()),
            "partial_pairs_excluded_from_comparison": int(
                pair_commentaries["ranking_eligible"].eq(False).sum()
            ),
        },
        "overall_spending_performance": {
            "annual_actual_ap_spend_eur": float(
                complete["annual_actual_ap_spend_eur"].sum()
            ),
            "annual_sales_adjusted_allowance_eur": float(
                complete["annual_sales_adjusted_allowance_eur"].sum()
            ),
            "annual_real_overspend_eur": float(
                complete["annual_real_overspend_eur"].sum()
            ),
            "positive_deviation_pair_count": int(
                complete["annual_real_overspend_eur"].gt(0).sum()
            ),
            "negative_deviation_pair_count": int(
                complete["annual_real_overspend_eur"].lt(0).sum()
            ),
            "interpretation": (
                "Totals include complete 12-month pairs only. Deviation is spend "
                "relative to the sales-adjusted allowance, not advertising ROI."
            ),
        },
        "highest_real_overspend_market": {
            "market": highest["market"],
            "annual_real_overspend_eur": float(
                highest["annual_real_overspend_eur"]
            ),
        },
        "most_favourable_sales_adjusted_spending_market": {
            "market": favorable["market"],
            "annual_real_overspend_eur": float(
                favorable["annual_real_overspend_eur"]
            ),
            "interpretation": (
                "Lowest aggregate real overspend among comparable markets; this "
                "does not establish the highest advertising ROI."
            ),
        },
        "products_requiring_investigation": investigations,
        "major_statistical_observation": (
            f"{int(complete['statistical_outlier'].sum())} complete-year pairs "
            "were flagged as high or low market outliers. Flags are investigation "
            "signals, not proof of cause."
        ),
        "priority_strategic_actions": priority_actions,
    }


def _json_safe(value):
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return float(value) if math.isfinite(float(value)) else None
    if pd.isna(value):
        return None
    return value


def save_commentary_results(dashboard, executive_summary, market_summaries,
                            pair_commentaries, strategic_recommendations,
                            ranking_commentaries):
    """Preserve existing dashboard data and write Module 3 JSON/Excel outputs."""
    excel_sheets = {
        "executive_summary": pd.DataFrame([executive_summary]),
        "market_commentary": market_summaries,
        "pair_commentary": pair_commentaries,
        "strategic_recommendations": strategic_recommendations,
        "ranking_commentary": ranking_commentaries,
    }
    dashboard["commentary"] = _json_safe({
        "executive_summary": executive_summary,
        "market_summaries": market_summaries.to_dict(orient="records"),
        "pair_commentaries": pair_commentaries.to_dict(orient="records"),
        "strategic_recommendations": strategic_recommendations.to_dict(
            orient="records"
        ),
        "ranking_commentaries": ranking_commentaries.to_dict(orient="records"),
    })
    json_text = json.dumps(
        _json_safe(dashboard), ensure_ascii=False, indent=2, allow_nan=False
    )

    with pd.ExcelWriter(
        OUTPUT_EXCEL, engine="openpyxl", mode="a", if_sheet_exists="replace"
    ) as writer:
        for sheet_name, frame in excel_sheets.items():
            frame.to_excel(writer, sheet_name=sheet_name, index=False)
    with open(DASHBOARD_JSON, "w", encoding="utf-8") as file:
        file.write(json_text)


def run_commentary():
    pair_stats, rankings, monthly, dashboard = load_statistical_results()
    pair_commentaries = generate_pair_commentary(pair_stats, monthly)
    recommendations = generate_strategic_recommendations(pair_commentaries)
    ranking_commentaries = generate_market_rankings_commentary(
        rankings, pair_commentaries
    )
    market_summaries = generate_market_summary(
        pair_commentaries, ranking_commentaries
    )
    executive_summary = generate_executive_summary(
        market_summaries, pair_commentaries, recommendations
    )
    save_commentary_results(
        dashboard,
        executive_summary,
        market_summaries,
        pair_commentaries,
        recommendations,
        ranking_commentaries,
    )

    expected_sheets = {
        "executive_summary",
        "market_commentary",
        "pair_commentary",
        "strategic_recommendations",
        "ranking_commentary",
    }
    actual_sheets = set(pd.ExcelFile(OUTPUT_EXCEL).sheet_names)
    if expected_sheets - actual_sheets:
        raise RuntimeError(
            f"Commentary sheets missing from workbook: {expected_sheets - actual_sheets}"
        )
    with open(DASHBOARD_JSON, "r", encoding="utf-8") as file:
        saved = json.load(file)
    if len(saved["commentary"]["market_summaries"]) != 6:
        raise RuntimeError("Expected six saved market summaries.")

    print("Business commentary completed.")
    print(f"Pair commentaries: {len(pair_commentaries)}")
    print(f"Markets summarized: {len(market_summaries)}")
    print(f"Ranking commentary rows: {len(ranking_commentaries)}")
    print(f"Strategic recommendations: {len(recommendations)}")
    print(f"Dashboard JSON updated: {DASHBOARD_JSON}")
    print(f"Commentary sheets added to: {OUTPUT_EXCEL}")


if __name__ == "__main__":
    run_commentary()

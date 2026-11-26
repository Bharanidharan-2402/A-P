# Philips Business Deviation Analysis

The project analyzes Advertising & Promotion (A&P) spend against a sales-adjusted allowance, detects unusual deviations, and presents executive commentary in a React dashboard.

## Completed modules

1. **ETL** — cleans source transactions, converts financial amounts to EUR, aggregates A&P and sales data, and calculates real overspend.
2. **Statistical analysis** — calculates annual product-country totals, detects market and monthly outliers, and ranks complete-year pairs.
3. **Business commentary** — generates evidence-based pair commentary, strategic recommendations, market summaries, rankings, and an executive summary.
4. **React dashboard** — provides overview, market performance, product-pair exploration, and recommendation views.

## Input data

Place `advertising_promotion_data.xlsx` in `data/`. The workbook must include the `transactions`, `products`, `currencies`, and `markets` sheets.

## Run the analysis pipeline

From the project directory in Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

The pipeline runs **ETL → statistical analysis → business commentary** and writes:

- `data/transformed_data.xlsx` — ETL, statistical, and commentary worksheets.
- `data/dashboard_data.json` — source records, statistical results, and the dashboard-ready `commentary` section.

Close `data\transformed_data.xlsx` in Excel before running the pipeline so it can be updated.

## Run the React dashboard

After running the Python pipeline, open another PowerShell terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite. To create and preview a production build:

```powershell
npm run build
npm run preview
```

The app loads `data/dashboard_data.json` directly through Vite. Run the Python pipeline before starting or refreshing the dashboard to use the latest results.

## Interpretation notes

- Financial amounts use EUR. Positive real overspend means actual A&P spend exceeded the sales-adjusted allowance; negative means it was below the allowance.
- Annual market comparisons and rankings use product-country pairs with 12 valid months. Partial-year pairs are shown separately and excluded from annual comparisons.
- Statistical flags are investigation signals, not proof of cause. Lower real overspend does not establish higher advertising ROI.

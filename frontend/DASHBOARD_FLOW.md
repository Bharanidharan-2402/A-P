# Dashboard Flow and Component Guide

## 1. What the dashboard is for

The dashboard helps finance and business leaders understand A&P spending relative to the allowance justified by sales. It brings the ETL, statistical analysis, and business commentary results into one interface so users can move from a company-level summary to a market, product-country pair, or recommended follow-up.

The React UI displays the results prepared by the Python pipeline. It does not recalculate the underlying real-overspend formula or statistical tests.

## 2. End-to-end data flow

```text
advertising_promotion_data.xlsx
        │
        ▼
main.py
        │
        ├── ETL (src/etl.py)
        │     Cleans, maps, converts to EUR, aggregates, and calculates real overspend
        │     Writes data/transformed_data.xlsx and the base dashboard_data.json
        │
        ├── Statistics (src/statistics.py)
        │     Calculates annual pair statistics, outlier evidence, and rankings
        │     Adds statistical results to the workbook and dashboard_data.json
        │
        └── Commentary (src/commentary.py)
              Adds executive, market, pair, ranking, and recommendation results
              Adds five Module 3 sheets to the workbook
                         │
                         ▼
frontend/src/App.jsx
        Loads data/dashboard_data.json through a Vite-served asset URL
        Stores the data, selected page, and selected market in React state
                         │
                         ▼
        Header / Sidebar / KPI cards / selected dashboard view
```

Run the Python pipeline before starting or refreshing the dashboard when the input data changes. In a production build, run the pipeline before `npm run build` so the JSON asset included in `frontend/dist` contains the latest results.

## 3. React startup and state flow

1. [`main.jsx`](./src/main.jsx) creates the React root and renders [`App`](./src/App.jsx#L627) inside `StrictMode`.
2. `App` fetches the JSON asset referenced by `dashboard_data.json?url`. While it loads, users see a loading state. A failed request or missing Module 3 commentary shows a data-unavailable message rather than a blank dashboard.
3. After loading, `App` reads the `commentary` section and keeps two main UI selections:
   - **Page**: Overview, Markets, Product pairs, or Recommendations.
   - **Market**: All markets or one selected market.
4. `App` chooses the relevant market totals and passes the data to the visible page. Changing the market updates the KPI cards and filters market-specific content.
5. Page navigation switches the view without reloading the application. Search boxes and page-specific filters narrow the already-loaded data.

## 4. Components and why they exist

All components below are defined in [`App.jsx`](./src/App.jsx).

| Component or helper | What it does | Why it is used |
|---|---|---|
| [`App`](./src/App.jsx#L627) | Loads dashboard JSON, owns page and market state, selects the data for the current view, and renders the application shell. | Keeps data loading and shared filters in one place so all views stay consistent. |
| [`Sidebar`](./src/App.jsx#L105) | Provides navigation and a short explanation of real overspend. | Gives users persistent access to the four analysis views and a reminder of the main financial concept. |
| [`Header`](./src/App.jsx#L69) | Shows the page title, market selector, and 12-month context. | Makes the current view and analysis scope visible while users navigate. |
| [`Metrics`](./src/App.jsx#L184) | Displays actual A&P spend, sales-adjusted allowance, real overspend, and statistical outlier count. | Provides a quick executive-level read before users explore charts or tables. |
| [`MetricCard`](./src/App.jsx#L149) | Renders one consistently styled KPI. | Keeps values, labels, explanatory notes, and visual emphasis consistent. |
| [`marketTotals`](./src/App.jsx#L165) | Chooses company-level totals for “All markets” or the selected market’s summary. | Ensures the KPI values follow the global market filter. |
| [`Overview`](./src/App.jsx#L369) | Composes the executive takeaway, comparison charts, investigation list, and priority actions. | Answers “what happened?” first, then points users to where to investigate. |
| [`MarketComparison`](./src/App.jsx#L239) | Displays actual A&P and sales-adjusted allowance as separate bars for each market; labels each with real overspend. | Allows a quick comparison of spend and allowance without confusing the two measures. |
| [`DeviationChart`](./src/App.jsx#L287) | Places market real-overspend values on either side of a zero line. | Makes positive (above allowance) and negative (below allowance) deviations easy to distinguish. |
| [`Exceptions`](./src/App.jsx#L342) | Shows up to four complete-year pairs with high statistical outlier flags, ordered by real overspend. | Surfaces investigation candidates without claiming the statistical flag proves a cause. |
| [`PriorityCard`](./src/App.jsx#L318) | Shows up to three high-priority recommendations, or the first available recommendations if none are high priority. | Makes the next possible actions visible without requiring a visit to the full recommendation list. |
| [`MarketPage`](./src/App.jsx#L439) | Shows market totals, observations, outlier counts, and each market’s three best and three worst ranked pairs. | Supports market-by-market comparison and retains the ranking context. |
| [`RankLine`](./src/App.jsx#L485) | Renders one product-country entry within a market’s best or worst ranking. | Keeps ranking rows compact and consistent. |
| [`PairExplorer`](./src/App.jsx#L506) | Provides a searchable pair table with coverage and statistical-evidence filters. | Lets users move from summary findings to the underlying product-country results and identify partial-year records. |
| [`SearchBox`](./src/App.jsx#L497) | Reusable search input used by the pair and recommendation views. | Avoids duplicating search styling and interaction. |
| [`RecommendationPage`](./src/App.jsx#L581) | Lists recommendations with product, country, market, priority, and supporting evidence; supports search and priority filtering. | Connects proposed actions back to the calculated evidence that triggered them. |
| [`SectionTitle`](./src/App.jsx#L223) | Renders a consistent section heading and optional navigation action. | Helps users scan dashboard panels and jump to a detailed view. |
| [`Icon`](./src/App.jsx#L38) | Renders the small inline SVG icons used throughout the interface. | Keeps icons crisp and avoids an additional icon-library dependency. |
| [`formatMoney`](./src/App.jsx#L25), [`formatPercent`](./src/App.jsx#L32) | Formats numeric values for display. | Makes financial values consistently readable as EUR and percentages, including missing values. |

The visual layout and responsive behavior are defined in [`App.css`](./src/App.css) and [`index.css`](./src/index.css). The Vite configuration in [`vite.config.js`](./vite.config.js) allows the development server to access the generated JSON file outside the `frontend` folder.

## 5. Which components appear on each page

These are views inside one React application, not separate browser routes. `App` switches the main content based on the selected page.

### Shared on every page

- [`Sidebar`](./src/App.jsx#L105) switches between the four views.
- [`Header`](./src/App.jsx#L69) shows the current view and the global market filter.
- [`Metrics`](./src/App.jsx#L184) shows the four KPI cards for the selected market or all markets.
- The footer is rendered inline by [`App`](./src/App.jsx#L627); it provides the currency, coverage, and statistical-interpretation reminder.
- [`Icon`](./src/App.jsx#L38), [`formatMoney`](./src/App.jsx#L25), and [`formatPercent`](./src/App.jsx#L32) are shared helpers used by several views.

### Page-specific components

| Page selected in the sidebar | Main component | Components inside the page | What the page is for |
|---|---|---|---|
| **Overview** | [`Overview`](./src/App.jsx#L369) | [`SectionTitle`](./src/App.jsx#L223), [`MarketComparison`](./src/App.jsx#L239), [`DeviationChart`](./src/App.jsx#L287), [`Exceptions`](./src/App.jsx#L342), [`PriorityCard`](./src/App.jsx#L318) | Gives an executive summary, compares spend and allowance, shows market deviations, highlights outliers, and previews priority actions. |
| **Markets** | [`MarketPage`](./src/App.jsx#L439) | [`RankLine`](./src/App.jsx#L485) | Shows market totals and each market’s best and worst ranked product-country pairs. |
| **Product pairs** | [`PairExplorer`](./src/App.jsx#L506) | [`SearchBox`](./src/App.jsx#L497) | Provides a searchable, filterable table of pair-level financial and statistical results, including partial-year coverage. |
| **Recommendations** | [`RecommendationPage`](./src/App.jsx#L581) | [`SearchBox`](./src/App.jsx#L497) | Lists actions with their product, country, priority, and supporting evidence. |

`MetricCard` is a child used by the shared `Metrics` component rather than a separate page. Likewise, `marketTotals` prepares the values for the shared KPI area; it is a data helper, not a visible page.

## 6. What each view answers

### Overview

The overview starts with four KPIs and an executive takeaway. It then compares spend with allowance by market, shows signed market deviations, highlights high statistical outlier pairs, and previews priority recommendations.

**Why:** Executives can see the overall direction and the strongest follow-up signals without first reading a detailed table.

### Markets

Each market card contains annual actual spend, sales-adjusted allowance, real overspend, outlier count, and best/worst pair rankings.

**Why:** Market totals are comparable only when they use the same complete-year coverage. The cards use the pre-aggregated complete-year market summaries and keep rankings local to each market.

### Product pairs

The table supports text search and filters for complete versus partial coverage and statistical outlier status. It displays spend, allowance, real overspend, deviation percentage, and statistical classification.

**Why:** Users can trace a high-level finding to the product-country combination behind it. Partial-year pairs remain visible for transparency, but are marked as not eligible for annual rankings and use their observed-period values.

### Recommendations

The recommendation list can be searched and filtered by market and priority. Each recommendation includes the rule/evidence context supplied by Module 3.

**Why:** Management can move from an identified deviation to a practical review step without treating correlation or statistical unusualness as proof of cause.

## 7. Important data and interpretation rules

- **Real overspend** follows the existing calculation: actual A&P spend minus the sales-adjusted allowance. The UI displays Module 3 output; it does not alter this formula.
- All financial amounts are shown in **EUR**.
- Annual pair rankings and market comparisons use pairs with **12 valid months**. Partial-year pairs are shown in the explorer but not mixed into annual rankings or market totals.
- Positive real overspend means spend exceeded the sales-adjusted allowance; negative real overspend means spend was below it.
- Financial direction and statistical unusualness are separate. A positive deviation is not automatically an outlier, and a negative deviation is not proof of strong advertising ROI.
- Lower real overspend is treated as more favourable for rankings, but it does not establish advertising ROI.
- Statistical flags are investigation signals, not proof of a campaign, market, or management cause.

## 8. Run locally

From the project directory, first run the Python pipeline as described in [`README.md`](../README.md). Then start the frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite. For a production build:

```powershell
npm run build
npm run preview
```

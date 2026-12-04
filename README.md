# Labor Market Dashboard

## Overview

An interactive analytics platform for monitoring U.S. labor market conditions using publicly available data from the Bureau of Labor Statistics (BLS) and the U.S. Census Bureau.

Designed for economic research, financial analysis, and workforce planning, the dashboard brings together national employment trends, labor demand, wages, and state-level comparisons in a single analytical experience. The project demonstrates an end-to-end data engineering solution, from API ingestion and transformation to automated data refreshes and cloud-hosted visualization.

## Dashboard features

The application organizes labor market analysis into four complementary views.

| View | Analytical question | Features |
| --- | --- | --- |
| **Overview** | Is the labor market strengthening or weakening? | Six KPI cards with latest values, monthly and annual changes, five-year trends, a monthly summary, U-3 versus U-6 unemployment, and payroll changes. |
| **Labor supply & churn** | How are workforce participation and labor demand evolving? | Participation, employment-population ratios, weekly hours, job openings, and quits. |
| **States** | Which states are outperforming or underperforming the national labor market? | Unemployment deviation map, ten highest and lowest unemployment rates, and a detailed comparison table. |
| **Demographics** | How does educational attainment relate to unemployment across states? | Education and unemployment scatter plot, labor-force-sized bubbles, linear trend line, and state detail table. |

Interactive charts include hover details, latest-value annotations, and recession shading for the 2020 downturn. KPI changes are color-coded according to the direction considered favorable for each indicator.

## Technical architecture

The solution separates data ingestion and processing from the application layer. Economic data is collected and persisted ahead of time, allowing the dashboard to serve analytics without calling external data APIs at runtime.

```mermaid
flowchart TD
    BLS["BLS Public Data API"] --> B["BLS ingestion"]
    ACS["Census ACS API"] --> C["Census ingestion"]
    B --> R["Raw JSON"]
    C --> R
    R --> T["Python / pandas transformation"]
    T --> DB["SQLite database"]
    DB --> G["GitHub repository"]
    G -->|Auto-deploy when enabled| H["Render"]
    H --> A["FastAPI + Jinja2"]
    A --> P["Interactive Plotly dashboard"]
    S["GitHub Actions — scheduled or manual"] -.-> B
    S -.-> C
    S -.-> T
    S -.-> G
```

### Technology stack

| Layer | Technology |
| --- | --- |
| Data ingestion | REST APIs, Python, requests |
| Transformation | pandas, NumPy |
| Storage and access | SQLite, SQLAlchemy |
| Application | FastAPI, Jinja2, Uvicorn |
| Visualization | Plotly, HTML, CSS |
| Automation | GitHub Actions |
| Deployment | Render, Gunicorn |
| Exploration | Jupyter Notebook |

## Data sources and coverage

The dashboard combines monthly economic time series with an annual demographic cross-section. BLS requests target the current calendar year and the preceding ten years, subject to source availability and API limits. Census ingestion selects the latest available ACS 1-year release from the preceding five years.

| Dataset | Source | Frequency | Geography |
| --- | --- | --- | --- |
| Current Population Survey (CPS) | BLS | Monthly | National |
| Current Employment Statistics (CES) | BLS | Monthly | National |
| Job Openings and Labor Turnover Survey (JOLTS) | BLS | Monthly | National |
| Local Area Unemployment Statistics (LAUS) | BLS | Monthly | 50 states, D.C., Puerto Rico (requested) |
| American Community Survey (ACS) | Census | Annual | State-level geographies returned by the API |

### Metric dictionary

The following BLS series are configured in [etl/fetch_bls.py](etl/fetch_bls.py). Monthly series are requested in seasonally adjusted form.

| Indicator | Definition | Unit | BLS series ID |
| --- | --- | --- | --- |
| Unemployment (U-3) | Unemployed as a share of the civilian labor force | % | `LNS14000000` |
| Underemployment (U-6) | Broad labor underutilization, including marginally attached workers and involuntary part-time employment | % | `LNS13327709` |
| Labor force participation | Labor force as a share of the civilian noninstitutional population aged 16+ | % | `LNS11300000` |
| Employment-population ratio | Employed share of the civilian noninstitutional population aged 16+ | % | `LNS12300000` |
| Prime-age employment ratio | Employment-population ratio for ages 25–54 | % | `LNS12300060` |
| Nonfarm payrolls | Total nonfarm payroll employment | Thousands of jobs | `CES0000000001` |
| Average hourly earnings | Average hourly earnings of total private employees | USD/hour | `CES0500000003` |
| Average weekly hours | Average weekly hours of total private employees | Hours | `CES0500000002` |
| Job openings | Total nonfarm job openings | Thousands | `JTS000000000000000JOL` |
| Quits rate | Voluntary quits as a share of employment | % | `JTS000000000000000QUR` |
| State unemployment | Unemployed as a share of the state labor force | % | `LASST{FIPS}0000000000003` |

ACS variables used by [etl/fetch_census.py](etl/fetch_census.py):

| Variable | Description |
| --- | --- |
| `B23025_003E` | Civilian labor force, age 16+ |
| `B23025_005E` | Unemployed civilian labor force |
| `B15003_022E` | Population age 25+ with a bachelor's degree as highest attainment |
| `B01001_001E` | Total population |

### Data model

The processed datasets are stored in `data/labor_market.db`.

| Table | Grain | Contents |
| --- | --- | --- |
| `bls_timeseries` | One observation per series and month | Series ID, name, geography, FIPS code, year, month, date, value |
| `census_state_snapshot` | One row per returned state-level geography | Population, civilian labor force, unemployed, bachelor's-degree count, derived rates |

## Data pipeline and automation

The pipeline is implemented as three independently executable Python scripts.

| Stage | Implementation | Output |
| --- | --- | --- |
| Extract BLS | [fetch_bls.py](etl/fetch_bls.py) — batches national and state series requests | `data/bls_raw.json` |
| Extract Census | [fetch_census.py](etl/fetch_census.py) — retrieves the latest available ACS 1-year snapshot | `data/census_raw.json` |
| Transform and load | [transform.py](etl/transform.py) — normalizes observations, maps geography, calculates rates, replaces SQLite tables | `data/labor_market.db` |

### Scheduled refresh

The [Refresh labor market data workflow](.github/workflows/refresh-data.yml) runs on the **10th, 20th, and 25th of each month at 14:00 UTC**. It installs dependencies, executes the ETL scripts, and commits the rebuilt database if its contents have changed. Render publishes the refreshed data when auto-deploy is enabled for the deployed branch.

To trigger an on-demand refresh, open the repository's **Actions** tab, select **Refresh labor market data**, and choose **Run workflow**. Scheduled execution requires the workflow to be present on the default branch. Repository write permissions are required for database commits.

### Data quality and validation

The current implementation checks HTTP responses and BLS request status, excludes annual-average and non-monthly BLS observations, converts values to numeric types, and standardizes dates and state identifiers. Invalid numeric values are coerced to missing values.

These are basic ingestion and transformation safeguards, not a comprehensive data quality framework. Explicit completeness, uniqueness, freshness, and reconciliation tests remain opportunities for improvement.

## Analytical methodology and limitations

- **Monthly and annual changes:** KPI deltas are absolute differences from the previous calendar month and the same month a year earlier. A delta is unavailable when the corresponding observation is missing. Rate changes are expressed in percentage points; payroll and openings changes are expressed in thousands.
- **Payroll growth:** The monthly payroll chart calculates differences between consecutive calendar months with reported employment levels and converts thousands into jobs.
- **State comparisons:** The unemployment gap is the latest state rate minus the latest national rate, expressed in percentage points. The reference months may differ.
- **Demographic analysis:** ACS unemployment is calculated as unemployed divided by civilian labor force. The current education measure divides the bachelor's-degree-only count by total population; it is not the conventional share of adults aged 25+ with a bachelor's degree or higher. The fitted linear relationship is descriptive, not causal.
- **Reporting lags and revisions:** JOLTS and state unemployment releases typically lag national CPS and CES releases. ACS is annual rather than monthly. Historical BLS observations can be revised, and the latest available period can differ across series.
- **Interpretation:** Directional KPI colors are analytical conventions, not definitive assessments of economic welfare. Earnings are nominal, not inflation-adjusted.

## Getting started

### Run the dashboard locally

The repository includes the processed SQLite database, so API credentials are not required to view the dashboard.

```bash
git clone https://github.com/janebugai/labor-market-dashboard.git
cd labor-market-dashboard
pip install -r requirements.txt
uvicorn dashboard.app:app --reload
```

Open [http://localhost:8000](http://localhost:8000). The `/health` endpoint returns a JSON status.

### Refresh data locally

API keys are optional but provide higher registered request limits. Obtain keys from [BLS](https://data.bls.gov/registrationEngine/) and the [Census Bureau](https://api.census.gov/data/key_signup.html), then configure a local `.env` file:

```dotenv
BLS_API_KEY=your_key_here
CENSUS_API_KEY=your_key_here
```

For scheduled refreshes, configure the same names as GitHub Actions repository secrets. Do not commit credentials.

Run the pipeline from the repository root:

```bash
python etl/fetch_bls.py
python etl/fetch_census.py
python etl/transform.py
```

Restart the application after rebuilding the database, since data is loaded at application startup.

## Repository structure

```text
labor-market-dashboard/
├── .github/workflows/
│   └── refresh-data.yml   # Scheduled and manual ETL execution
├── etl/
│   ├── fetch_bls.py       # National and state economic indicators
│   ├── fetch_census.py    # ACS demographic data
│   └── transform.py       # Transformation and SQLite loading
├── data/
│   ├── labor_market.db    # Committed analytical database
│   └── *.json             # Generated raw responses (gitignored)
├── dashboard/
│   ├── app.py             # FastAPI application and Plotly charts
│   └── templates/
│       └── index.html     # Server-rendered dashboard
├── notebooks/
│   └── exploration.ipynb  # Exploratory analysis
├── render.yaml            # Render deployment blueprint
├── .python-version        # Python runtime version
├── requirements.txt
└── README.md
```

## Deployment

The application is configured for Render using the included [Blueprint](render.yaml).

1. Push the repository to GitHub.
2. In Render, select **New + → Blueprint**, connect this repository, and apply the configuration.
3. Enable auto-deploy for the deployed branch to publish refreshed database commits.

| Setting | Configuration |
| --- | --- |
| Runtime | Python 3.11.9 |
| Plan | Free |
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn dashboard.app:app -k uvicorn.workers.UvicornWorker -w 2 -b 0.0.0.0:$PORT --timeout 120` |
| Health check | `/health` |

Free instances may spin down when idle, resulting in a slower first request. The application serves the committed database and does not require BLS or Census credentials at runtime.

## Roadmap

- Add unemployment forecasting using Prophet or ARIMA.
- Introduce API response caching and improve refresh reliability.
- Add automated data quality and freshness checks.
- Align state and national comparison periods.
- Refine the educational attainment metric to use the population aged 25+ and include higher degrees.

## References

- [BLS Public Data API](https://www.bls.gov/developers/)
- [Census Bureau ACS 1-year API](https://www.census.gov/data/developers/data-sets/acs-1year.html)
- [NBER Business Cycle Dating](https://www.nber.org/research/business-cycle-dating)

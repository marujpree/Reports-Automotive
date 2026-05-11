# AutoReport

A full-stack tool to **visualize and interpret** vehicle inventory data and surface **software-detected faults** across 500–5,000-record datasets. AutoReport combines rule-based anomaly checks with an unsupervised IsolationForest model to assign a 0–100 risk score per record, then renders an interactive dashboard alongside a multi-page PDF report.

**Stack:** Python · Flask · pandas · NumPy · scikit-learn · matplotlib · fpdf2 · React · Vite · Recharts

---

## Data Interpretation & Software Fault Detection Pipeline

The diagram below shows the complete data flow — from CSV ingestion through schema validation, rule-based + ML fault detection, severity scoring, and dashboard / PDF rendering.

![AutoReport Fault Detection & Isolation Pipeline](diagrams/fault_flow.png)

> Source: [`diagrams/fault_flow.drawio`](diagrams/fault_flow.drawio) — open in [draw.io](https://app.diagrams.net/) to edit.

### How it works

| Stage | File | What happens |
|---|---|---|
| **Ingestion** | `services/parser.py` | `pandas.read_csv()` reads the uploaded file; non-CSV uploads are rejected with a 400 before reaching pandas |
| **Schema validation** | `services/parser.py` + `config.py` | Required columns: `StockNo`, `VIN`, `Year`, `MakeName`, `ModelName`, `StockType`, `MSRP`, `Age` (plus optional `Status`, `Mileage`). Header aliases auto-mapped. Missing required columns → 400 error |
| **Type coercion** | `services/parser.py` | `Age`, `MSRP`, `Mileage` cast to numeric; unparseable values become `NaN` and surface in the flagged table |
| **Rule-based fault detection** | `services/analyzer.py` | 5 deterministic anomaly checks run across the full dataset — see table below |
| **ML anomaly detection** | `services/anomaly_ml.py` | Unsupervised IsolationForest over engineered numeric features (Year, Age, MSRP, Mileage, log-mileage, price-per-year, MSRP residual vs make median, StockType one-hot). Auto-skipped under 100 rows |
| **IQR outlier detection** | `services/anomaly_ml.py` | Robust per-(Make, StockType) MSRP outlier flag (k=1.5) with global fallback for small groups — non-Gaussian alternative to the z-score check |
| **Severity scoring** | `services/severity.py` | Each fault assigned a tier (Low / Medium / High / Critical) scaled by magnitude. Pricing severity is bumped a tier when z-score and IQR agree |
| **Risk score** | `services/severity.py` | Composite 0–100 score = rule severity + ML score (min-max scaled IsolationForest output) + multi-signal correlation bonus |
| **KPI aggregation** | `services/kpis.py` | Inventory Health Score, fault rate per class, risk-tier distribution, price-to-market gap, MSRP coefficient of variation per make, mileage-per-year ratios |
| **Visualization** | `services/charts.py` + `components/` | matplotlib charts for the PDF; Recharts interactive scatter + KPI cards + fault-severity bars in the React dashboard |
| **Report generation** | `services/pdf_builder.py` | Multi-page PDF — Inventory Health Score banner, Software Fault Detection section, Risk Tier Distribution, MSRP-vs-Age scatter, Top 10 Highest-Risk Vehicles, classic inventory charts, Flagged Vehicles table |
| **CSV export** | `app.py` `/api/flagged-csv` | Flagged vehicles downloadable as standalone CSV including RiskScore, RiskTier, severity details |

### 6 Anomaly Classes (5 rule-based + 1 ML)

| # | Class | Detector | Logic | Severity scaling |
|---|---|---|---|---|
| 1 | **Duplicate VIN** | rule | `duplicated(subset=["VIN"])` (ignores blanks) | fixed High |
| 2 | **High-Mileage Outlier** | rule | `StockType == "Used" & Mileage > 150k` | by `Mileage / 150k` ratio |
| 3 | **Pricing Anomaly** | rule | MSRP z-score vs fleet average, threshold 3σ | by `|z|`; +1 tier if IQR detector agrees |
| 4 | **Missing Required Field** | rule | `NaN` in Age, MSRP, or (when supplied) Mileage | fixed Medium |
| 5 | **Stale Inventory** | rule | `Age > threshold` days on lot | by `Age / threshold` ratio |
| 6 | **ML Anomaly** | IsolationForest | unsupervised score on engineered features | fixed Medium |

Checks are non-exclusive — a vehicle can fail multiple classes, and multi-signal correlation adds a bonus to the composite RiskScore.

### Inventory Health KPIs

The dashboard surfaces a composite **Inventory Health Score (0–100)** weighting five normalized sub-scores:

| Sub-score | Weight | Signal |
|---|---|---|
| Flagged rate | 30% | % records with any rule-based fault |
| Aging | 25% | mean Age relative to the stale threshold |
| Risk tier | 20% | % records in the Critical tier |
| ML anomaly | 15% | % records flagged by IsolationForest (neutral when ML is skipped) |
| Pricing dispersion | 10% | MSRP coefficient of variation |

Other KPIs computed and rendered in both the dashboard and PDF: Herfindahl make-concentration index, carrying cost (floor-plan APR @ 9%), aging cohorts (0–30 / 30–60 / 60–90 / 90–180 / 180+ days), MSRP coefficient of variation per make, price-to-market gap (MSRP vs (Make, Model, Year) peer-group median), mileage-per-vehicle-year for used cars.

---

## Project Structure

```
AutoReport/
├── backend/
│   ├── app.py                       # Flask API — /api/analyze, /api/report, /api/flagged-csv
│   ├── config.py                    # Thresholds, severity weights, ML constants
│   ├── requirements.txt
│   └── services/
│       ├── analyzer.py              # Rule-based fault detection + orchestrator
│       ├── anomaly_ml.py            # IsolationForest + IQR outlier detection
│       ├── severity.py              # Severity classification + composite RiskScore
│       ├── kpis.py                  # Inventory Health Score + extended KPIs
│       ├── charts.py                # matplotlib chart builders (rule + risk)
│       ├── parser.py                # CSV ingestion & schema validation
│       └── pdf_builder.py           # Multi-page PDF assembly
├── frontend/
│   └── src/
│       ├── App.jsx
│       └── components/
│           ├── UploadForm.jsx       # CSV upload + threshold input
│           ├── DownloadButton.jsx
│           ├── ResultsDashboard.jsx # Interactive dashboard shell
│           ├── KPICards.jsx         # KPI tile grid
│           ├── FaultAlerts.jsx      # Per-class fault breakdown with severity bars
│           ├── AnomalyScatter.jsx   # Recharts MSRP-vs-Age scatter colored by risk
│           └── RiskScoreTable.jsx   # Top-N highest-risk vehicles
├── diagrams/
│   ├── fault_flow.png               # Pipeline diagram (hosted here)
│   └── fault_flow.drawio            # draw.io source — editable
└── README.md
```

---

## Setup

### Backend

```bash
cd backend
pip install -r requirements.txt
python app.py          # runs on http://localhost:5000
```

### Frontend

```bash
cd frontend
npm install
npm run dev            # runs on http://localhost:5173
```

---

## API Reference

### `POST /api/analyze`

Accepts a multipart form with a `.csv` file. Returns a JSON payload with all KPIs, fault counts, severity distribution, risk-tier histogram, top-N risk records, and scatter-plot points for the dashboard. This is the primary endpoint powering the React dashboard.

### `POST /api/report`

Accepts a multipart form with a `.csv` file. Returns a multi-page PDF including the Inventory Health Score banner, Software Fault Detection summary, risk charts, and the Top 10 Highest-Risk Vehicles table.

| Field | Type | Default | Description |
|---|---|---|---|
| `file` | File | — | Inventory CSV (required) |
| `threshold` | int | `60` | Days-on-lot threshold for stale-inventory detection |
| `dealer_name` | string | — | Optional dealer name for report header |

**Errors:**
- `400` — No file, non-CSV file, or missing required columns

### `POST /api/flagged-csv`

Same parameters as above. Returns a CSV of every flagged record including the new `RiskScore`, `RiskTier`, and `FaultSeverities` columns.

---

## Required CSV Columns

```
StockNo  VIN  Year  MakeName  ModelName  Status  StockType  MSRP  Mileage  Age
```

`Age` = days the vehicle has been on the lot. Any vehicle with `Age > threshold` is flagged as stale inventory in the exception table.

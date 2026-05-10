# AutoReport

A full-stack tool that transforms 500–5,000-row dealer inventory CSVs into formatted multi-page PDF reports in under 30 seconds, with built-in fault detection to isolate anomalous records before report generation.

**Stack:** Python · Flask · pandas · fpdf2 · matplotlib · React · Vite

---

## Fault Detection & Isolation Pipeline

The diagram below shows the complete data flow — from CSV ingestion through schema validation, anomaly detection, and PDF report generation.

![AutoReport Fault Detection & Isolation Pipeline](diagrams/fault_flow.png)

> Source: [`diagrams/fault_flow.drawio`](diagrams/fault_flow.drawio) — open in [draw.io](https://app.diagrams.net/) to edit.

### How it works

| Stage | File | What happens |
|---|---|---|
| **Ingestion** | `services/parser.py` | `pandas.read_csv()` reads the uploaded file; non-CSV uploads are rejected with a 400 before reaching pandas |
| **Schema validation** | `services/parser.py` + `config.py` | Checks for all 10 required columns (`StockNo`, `VIN`, `Year`, `MakeName`, `ModelName`, `Status`, `StockType`, `MSRP`, `Mileage`, `Age`). Missing columns → 400 error, request aborted |
| **Type coercion** | `services/parser.py` | `Age`, `MSRP`, and `Mileage` cast to numeric; unparseable values become `NaN` and surface in the flagged table |
| **Fault detection** | `services/analyzer.py` | 5 anomaly checks run across the full dataset — see table below |
| **Isolation** | `services/analyzer.py` | Vehicles that fail any check are extracted to a `flagged` DataFrame with a `FaultReasons` column listing every matched class |
| **Chart generation** | `services/charts.py` | 4 matplotlib charts: Inventory by Make, Age Histogram, MSRP by Stock Type, Top 10 Models |
| **Report generation** | `services/pdf_builder.py` | Multi-page PDF — Page 1: Summary KPIs, Page 2: Charts, Page N: Flagged Vehicles Anomaly Report |
| **CSV export** | `app.py` `/api/flagged-csv` | Flagged vehicles also downloadable as a standalone CSV for dealer review |

### 5 Anomaly Classes

| # | Class | Logic | Threshold |
|---|---|---|---|
| 1 | **Duplicate VIN** | `duplicated(subset=["VIN"], keep=False)` | any duplicate |
| 2 | **High-Mileage Outlier** | `StockType == "Used" & Mileage > threshold` | 150,000 mi (configurable) |
| 3 | **Pricing Anomaly** | MSRP z-score against fleet average | z > 3σ (configurable) |
| 4 | **Missing Required Field** | `NaN` in Age, MSRP, or Mileage after type coercion | any NaN |
| 5 | **Stale Inventory** | `Age > threshold` days on lot | 60 days (configurable) |

Checks are non-exclusive — a vehicle can fail multiple classes. All matched reasons are concatenated in the `FaultReasons` column of the exception table.

---

## Project Structure

```
AutoReport/
├── backend/
│   ├── app.py                  # Flask API — /api/report, /api/flagged-csv
│   ├── config.py               # DAYS_THRESHOLD, REQUIRED_COLUMNS
│   ├── requirements.txt
│   └── services/
│       ├── analyzer.py         # Fault detection & inventory stats
│       ├── charts.py           # matplotlib chart builders
│       ├── parser.py           # CSV ingestion & schema validation
│       └── pdf_builder.py      # Multi-page PDF assembly
├── frontend/
│   └── src/
│       ├── App.jsx
│       └── components/
│           ├── UploadForm.jsx  # CSV upload + threshold input
│           └── DownloadButton.jsx
├── diagrams/
│   ├── fault_flow.png          # Pipeline diagram (hosted here)
│   └── fault_flow.drawio       # draw.io source — editable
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

### `POST /api/report`

Accepts a multipart form with a `.csv` file. Returns a PDF.

| Field | Type | Default | Description |
|---|---|---|---|
| `file` | File | — | Inventory CSV (required) |
| `threshold` | int | `60` | Days-on-lot threshold for fault detection |
| `dealer_name` | string | — | Optional dealer name for report header |

**Errors:**
- `400` — No file, non-CSV file, or missing required columns

### `POST /api/flagged-csv`

Same parameters as above. Returns a CSV of only the flagged (stale) vehicles.

---

## Required CSV Columns

```
StockNo  VIN  Year  MakeName  ModelName  Status  StockType  MSRP  Mileage  Age
```

`Age` = days the vehicle has been on the lot. Any vehicle with `Age > threshold` is flagged as stale inventory in the exception table.

from io import BytesIO

import numpy as np
import pandas as pd
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS

from services.analyzer import analyze
from services.charts import (
    make_age_cohorts,
    make_age_histogram,
    make_inventory_by_make,
    make_msrp_by_type,
    make_risk_histogram,
    make_risk_scatter,
    make_severity_stacked,
    make_top_models,
)
from services.parser import CSVValidationError, parse_csv
from services.pdf_builder import build_pdf


def _scrub_for_json(value):
    """Recursively replace NaN/Inf in dicts/lists so jsonify never emits invalid JSON."""
    if isinstance(value, dict):
        return {k: _scrub_for_json(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_scrub_for_json(v) for v in value]
    if isinstance(value, float) and (np.isnan(value) or np.isinf(value)):
        return None
    if isinstance(value, (np.floating,)):
        f = float(value)
        return None if (np.isnan(f) or np.isinf(f)) else f
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, np.bool_):
        return bool(value)
    return value

app = Flask(__name__)
CORS(app)


def _validation_payload(err: CSVValidationError) -> dict:
    return {
        "error": str(err),
        "missing": err.missing,
        "found": err.found,
    }


@app.route("/api/report", methods=["POST"])
def generate_report():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if not file.filename.endswith(".csv"):
        return jsonify({"error": "File must be a CSV"}), 400

    try:
        threshold = int(request.form.get("threshold", 60))
    except (ValueError, TypeError):
        threshold = 60

    dealer_name = request.form.get("dealer_name", "").strip() or None

    try:
        df, present = parse_csv(file.stream)
        stats = analyze(df, threshold=threshold, present=present)

        chart_bytes = make_inventory_by_make(stats["make_counts"])
        age_hist_bytes = make_age_histogram(df["Age"].dropna())
        msrp_type_bytes = make_msrp_by_type(
            stats["avg_new_msrp"],
            stats["avg_used_msrp"],
            stats.get("avg_demo_msrp", 0.0),
        )
        top_models_bytes = make_top_models(stats["model_counts"])
        cohort_bytes = make_age_cohorts(stats["cohort_counts"])
        risk_hist_bytes = make_risk_histogram(stats["risk_tier_distribution"])
        risk_scatter_bytes = make_risk_scatter(stats["scored"])
        severity_bytes = make_severity_stacked(stats["fault_rate_by_class"])

        pdf_bytes = build_pdf(
            stats,
            stats["flagged"],
            chart_bytes,
            age_hist_bytes=age_hist_bytes,
            msrp_type_bytes=msrp_type_bytes,
            top_models_bytes=top_models_bytes,
            cohort_bytes=cohort_bytes,
            risk_hist_bytes=risk_hist_bytes,
            risk_scatter_bytes=risk_scatter_bytes,
            severity_bytes=severity_bytes,
            threshold=threshold,
            dealer_name=dealer_name,
            present=present,
        )
    except CSVValidationError as e:
        return jsonify(_validation_payload(e)), 400
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

    return send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name="report.pdf",
    )


@app.route("/api/analyze", methods=["POST"])
def analyze_endpoint():
    """JSON-only analytics endpoint. Returns KPIs + faults + risk scoring for the dashboard."""
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if not file.filename.endswith(".csv"):
        return jsonify({"error": "File must be a CSV"}), 400

    try:
        threshold = int(request.form.get("threshold", 60))
    except (ValueError, TypeError):
        threshold = 60

    try:
        df, present = parse_csv(file.stream)
        stats = analyze(df, threshold=threshold, present=present)
    except CSVValidationError as e:
        return jsonify(_validation_payload(e)), 400
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

    scored = stats.pop("scored")
    flagged = stats.pop("flagged")

    # Scatter points for the dashboard chart (cap to keep payload small).
    scatter_cols = ["StockNo", "VIN", "MakeName", "ModelName",
                    "Age", "MSRP", "RiskScore", "RiskTier"]
    scatter_available = [c for c in scatter_cols if c in scored.columns]
    scatter = (
        scored[scatter_available]
        .dropna(subset=["MSRP", "Age"])
        .head(2000)
        .replace({np.nan: None})
        .to_dict(orient="records")
    )

    flagged_records = (
        flagged.head(500).replace({np.nan: None}).to_dict(orient="records")
    )

    payload = {
        **stats,
        "scatter_points": scatter,
        "flagged_records": flagged_records,
        "flagged_count": int(len(flagged)),
    }
    return jsonify(_scrub_for_json(payload))


@app.route("/api/flagged-csv", methods=["POST"])
def export_flagged_csv():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if not file.filename.endswith(".csv"):
        return jsonify({"error": "File must be a CSV"}), 400

    try:
        threshold = int(request.form.get("threshold", 60))
    except (ValueError, TypeError):
        threshold = 60

    try:
        df, present = parse_csv(file.stream)
        stats = analyze(df, threshold=threshold, present=present)
        flagged_df = stats["flagged"]
    except CSVValidationError as e:
        return jsonify(_validation_payload(e)), 400
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

    csv_bytes = flagged_df.to_csv(index=False).encode("utf-8")
    return send_file(
        BytesIO(csv_bytes),
        mimetype="text/csv",
        as_attachment=True,
        download_name="flagged_vehicles.csv",
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)

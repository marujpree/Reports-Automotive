from io import BytesIO

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS

from services.analyzer import analyze
from services.charts import (
    make_age_histogram,
    make_inventory_by_make,
    make_msrp_by_type,
    make_top_models,
)
from services.parser import parse_csv
from services.pdf_builder import build_pdf

app = Flask(__name__)
CORS(app)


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
        df = parse_csv(file.stream)
        stats = analyze(df, threshold=threshold)

        chart_bytes = make_inventory_by_make(stats["make_counts"])
        age_hist_bytes = make_age_histogram(df["Age"].dropna())
        msrp_type_bytes = make_msrp_by_type(stats["avg_new_msrp"], stats["avg_used_msrp"])
        top_models_bytes = make_top_models(stats["model_counts"])

        pdf_bytes = build_pdf(
            stats,
            stats["flagged"],
            chart_bytes,
            age_hist_bytes=age_hist_bytes,
            msrp_type_bytes=msrp_type_bytes,
            top_models_bytes=top_models_bytes,
            threshold=threshold,
            dealer_name=dealer_name,
        )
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
        df = parse_csv(file.stream)
        stats = analyze(df, threshold=threshold)
        flagged_df = stats["flagged"]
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

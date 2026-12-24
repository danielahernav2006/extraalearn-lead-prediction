"""ExtraaLearn lead-scoring API."""
import json
import logging
import math
import os
from pathlib import Path

import joblib
import pandas as pd
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

BASE_DIR = Path(__file__).resolve().parent
model = joblib.load(BASE_DIR / "model.joblib")
config = json.loads((BASE_DIR / "model_config.json").read_text())

# Accepted input limits. Values outside the training range are scored but flagged.
NUMERIC_RULES = {
    "age": {"integer": True, "min": 16, "max": 100},
    "website_visits": {"integer": True, "min": 0, "max": 1000},
    "time_spent_on_website": {"integer": False, "min": 0, "max": 86400},
    "page_views_per_visit": {"integer": False, "min": 0, "max": 500},
}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
logging.basicConfig(level=logging.INFO)


def error(status, code, message, details=None):
    body = {"status": "error", "error": {"code": code, "message": message, "details": details or []}}
    return jsonify(body), status


def validate(payload):
    """Return (clean_record, errors, warnings)."""
    errors, warnings, record = [], [], {}
    for field in sorted(set(payload) - set(config["features"])):
        errors.append({"field": field, "issue": "unknown field"})

    for field in config["features"]:
        if field not in payload or payload[field] is None:
            errors.append({"field": field, "issue": "required field is missing"})
            continue
        value = payload[field]

        if field in config["categories"]:
            allowed = config["categories"][field]
            if value not in allowed:
                errors.append({"field": field, "issue": f"must be one of {allowed}"})
                continue
        else:
            rule = NUMERIC_RULES[field]
            # bool is a subclass of int in Python, so it is rejected explicitly
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                errors.append({"field": field, "issue": "must be a number"})
                continue
            if not (rule["min"] <= value <= rule["max"]) or not math.isfinite(value):
                errors.append({"field": field, "issue": f"must be between {rule['min']} and {rule['max']}"})
                continue
            if rule["integer"] and value != int(value):
                errors.append({"field": field, "issue": "must be a whole number"})
                continue
            low, high = config["numeric_training_ranges"][field]
            if not low <= value <= high:
                warnings.append(f"{field}={value} is outside the training range {low:g}-{high:g}")
        record[field] = value
    return record, errors, warnings


def priority(probability):
    if probability >= config["high_priority_threshold"]:
        return "High"
    return "Medium" if probability >= config["threshold"] else "Low"


@app.get("/")
def home():
    return jsonify({"service": "ExtraaLearn lead scoring API", "endpoints": ["GET /health", "POST /predict"]})


@app.get("/health")
def health():
    return jsonify({"status": "ok", "model": config["model_name"], "threshold": config["threshold"]})


@app.post("/predict")
@app.post("/v1/predict")
def predict():
    if not request.is_json:
        return error(415, "unsupported_media_type", "Send the lead as application/json.")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error(400, "invalid_json", "The request body must be one JSON object.")

    record, errors, warnings = validate(payload)
    if errors:
        return error(422, "validation_error", "Some fields are invalid.", errors)

    frame = pd.DataFrame([record], columns=config["features"])
    probability = float(model.predict_proba(frame)[0, 1])
    prediction = int(model.predict(frame)[0])
    return jsonify({
        "status": "success",
        "prediction": prediction,
        "label": "Flag for follow-up" if prediction else "Do not prioritise",
        "conversion_probability": round(probability, 4),
        "priority": priority(probability),
        "threshold": config["threshold"],
        "warnings": warnings,
    })


@app.errorhandler(HTTPException)
def handle_http_error(exc):
    return error(exc.code, exc.name.lower().replace(" ", "_"), exc.description)


@app.errorhandler(Exception)
def handle_unexpected_error(exc):
    app.logger.exception("Unhandled error")
    return error(500, "internal_error", "The prediction could not be completed.")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))

"""
Smart Farming Flask Backend
Provides sensor data ingestion, ML analysis, and RL irrigation decisions.
All data is stored in-memory (no database).
"""

import os
import sys
import random
from datetime import datetime, timezone

from flask import Flask, request, jsonify
from flask_cors import CORS

# Ensure the backend directory is on sys.path so ml_model and rl_agent can be imported
_backend_dir = os.path.dirname(os.path.abspath(__file__))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

from ml_model import ml_model  # noqa: E402
from rl_agent  import rl_agent  # noqa: E402

# ─── App Setup ────────────────────────────────────────────────────────────────

app = Flask(__name__)
CORS(app)  # Allow cross-origin requests from the Vite frontend

# ─── In-Memory Storage ────────────────────────────────────────────────────────

latest_sensor: dict | None = None   # Most recent sensor reading + analysis
sensor_history: list[dict] = []     # Rolling list of the last 50 readings

MAX_HISTORY = 50


# ─── Analysis Engine ─────────────────────────────────────────────────────────

def run_analysis(temperature: float, humidity: float, soil_moisture: int) -> dict:
    """
    Combine ML + RL outputs into a unified analysis result.
    Also generates an alert if soil moisture is critically low.
    """
    ml_result = ml_model.predict(temperature, humidity, soil_moisture)
    rl_result  = rl_agent.decide(temperature, soil_moisture)

    # Combine irrigation recommendation (both models agree → higher confidence)
    ml_says_water = ml_result["ml_recommendation"] == "Water"
    rl_says_water = rl_result["rl_decision"] == "Water"

    if ml_says_water and rl_says_water:
        irrigation_recommendation = "Irrigation Recommended"
    elif not ml_says_water and not rl_says_water:
        irrigation_recommendation = "No Water Needed"
    else:
        # Fallback to RL when models disagree (RL is more context-aware)
        irrigation_recommendation = (
            "Irrigation Recommended" if rl_says_water else "No Water Needed"
        )

    # Alert if critically dry
    alert = None
    if soil_moisture < 200:
        alert = "Critical Alert: Soil moisture is dangerously low! Immediate irrigation required."
    elif humidity < 30:
        alert = "Warning: Low humidity detected. Monitor crop stress levels."
    elif temperature > 38:
        alert = "Warning: High temperature detected. Ensure adequate water supply."

    return {
        "ml_recommendation"      : ml_result["ml_recommendation"],
        "rl_decision"            : rl_result["rl_decision"],
        "irrigation_recommendation": irrigation_recommendation,
        "crop_suggestion"        : ml_result["crop_suggestion"],
        "soil_state"             : rl_result["soil_state"],
        "temp_state"             : rl_result["temp_state"],
        "alert"                  : alert,
        "ml_confidence"          : ml_result["ml_confidence"],
        "rl_q_values"            : rl_result["rl_q_values"],
    }


def build_response(temperature: float, humidity: float, soil_moisture: int) -> dict:
    """Build a full sensor response payload including analysis."""
    analysis = run_analysis(temperature, humidity, soil_moisture)
    reading  = {
        "temperature"  : temperature,
        "humidity"     : humidity,
        "soil_moisture": soil_moisture,
        "timestamp"    : datetime.now(timezone.utc).isoformat(),
        "analysis"     : analysis,
    }
    return reading


def store_reading(reading: dict):
    """Store a reading in memory (latest + rolling history)."""
    global latest_sensor, sensor_history
    latest_sensor = reading
    sensor_history.append(reading)
    if len(sensor_history) > MAX_HISTORY:
        sensor_history = sensor_history[-MAX_HISTORY:]


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/farm-api/healthz")
@app.route("/api/healthz")
def health():
    return jsonify({"status": "ok"})


@app.route("/farm-api/sensor-data", methods=["GET"])
@app.route("/api/sensor-data", methods=["GET"])
def get_sensor_data():
    """Return the latest stored sensor reading (or defaults if none yet)."""
    if latest_sensor is None:
        # Return sensible defaults before any reading is submitted
        default = build_response(22.0, 60.0, 512)
        store_reading(default)
        return jsonify(default)
    return jsonify(latest_sensor)


@app.route("/farm-api/sensor-data", methods=["POST"])
@app.route("/api/sensor-data", methods=["POST"])
def post_sensor_data():
    """Accept a sensor reading, analyse it, and store in memory."""
    data = request.get_json(force=True, silent=True) or {}

    # Validate input fields
    try:
        temperature   = float(data["temperature"])
        humidity      = float(data["humidity"])
        soil_moisture = int(data["soil_moisture"])
    except (KeyError, ValueError, TypeError) as exc:
        return jsonify({"error": f"Invalid payload: {exc}"}), 400

    reading = build_response(temperature, humidity, soil_moisture)
    store_reading(reading)
    return jsonify(reading)


@app.route("/farm-api/simulate", methods=["POST"])
@app.route("/api/simulate", methods=["POST"])
def simulate():
    """Generate random sensor values and run analysis (for demo / testing)."""
    temperature   = round(random.uniform(5, 45), 1)
    humidity      = round(random.uniform(10, 100), 1)
    soil_moisture = random.randint(0, 1024)

    reading = build_response(temperature, humidity, soil_moisture)
    store_reading(reading)
    return jsonify(reading)


@app.route("/farm-api/analysis", methods=["GET"])
@app.route("/api/analysis", methods=["GET"])
def get_analysis():
    """Return only the analysis part of the latest sensor reading."""
    if latest_sensor is None:
        default = build_response(22.0, 60.0, 512)
        store_reading(default)
        return jsonify(default["analysis"])
    return jsonify(latest_sensor["analysis"])


@app.route("/farm-api/history", methods=["GET"])
@app.route("/api/history", methods=["GET"])
def get_history():
    """Return the full rolling history of sensor readings."""
    return jsonify({"readings": sensor_history})


@app.route("/farm-api/export", methods=["GET"])
@app.route("/api/export", methods=["GET"])
def export_data():
    """Export all current data as a downloadable JSON payload."""
    if latest_sensor is None:
        default = build_response(22.0, 60.0, 512)
        store_reading(default)

    payload = {
        "exported_at"  : datetime.now(timezone.utc).isoformat(),
        "latest_sensor": latest_sensor,
        "history"      : sensor_history,
    }
    return jsonify(payload)


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"[Flask] Starting Smart Farm API on port {port}")
    app.run(host="0.0.0.0", port=port, debug=False)

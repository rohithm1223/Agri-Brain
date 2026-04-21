"""
Smart Farming - Single Flask Application
Serves both the frontend (Jinja2 templates) and the API.
All data stored in-memory only (no database).
"""

import os
import sys
import random
from datetime import datetime, timezone

from flask import Flask, request, jsonify, render_template

_dir = os.path.dirname(os.path.abspath(__file__))
_backend_dir = os.path.join(_dir, "backend")
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

from ml_model import ml_model
from rl_agent import rl_agent
from crop_advisor import rank_crops

app = Flask(__name__, template_folder="templates", static_folder="static")

# ── In-Memory Storage ─────────────────────────────────────────────────────────

latest_sensor: dict | None = None
sensor_history: list[dict] = []
MAX_HISTORY = 50


# ── Analysis Engine ───────────────────────────────────────────────────────────

def run_analysis(temperature: float, humidity: float, soil_moisture: int) -> dict:
    ml_result = ml_model.predict(temperature, humidity, soil_moisture)
    rl_result = rl_agent.decide(temperature, soil_moisture)

    ml_says_water = ml_result["ml_recommendation"] == "Water"
    rl_says_water = rl_result["rl_decision"] == "Water"

    if ml_says_water and rl_says_water:
        irrigation_recommendation = "Irrigation Recommended"
    elif not ml_says_water and not rl_says_water:
        irrigation_recommendation = "No Water Needed"
    else:
        irrigation_recommendation = "Irrigation Recommended" if rl_says_water else "No Water Needed"

    alert = None
    if soil_moisture < 200:
        alert = "Critical Alert: Soil moisture is dangerously low! Immediate irrigation required."
    elif humidity < 30:
        alert = "Warning: Low humidity detected. Monitor crop stress levels."
    elif temperature > 38:
        alert = "Warning: High temperature detected. Ensure adequate water supply."

    return {
        "ml_recommendation": ml_result["ml_recommendation"],
        "rl_decision": rl_result["rl_decision"],
        "irrigation_recommendation": irrigation_recommendation,
        "crop_suggestion": ml_result["crop_suggestion"],
        "soil_state": rl_result["soil_state"],
        "temp_state": rl_result["temp_state"],
        "alert": alert,
        "ml_confidence": ml_result["ml_confidence"],
        "rl_q_values": rl_result["rl_q_values"],
    }


def build_response(temperature: float, humidity: float, soil_moisture: int) -> dict:
    analysis = run_analysis(temperature, humidity, soil_moisture)
    return {
        "temperature": temperature,
        "humidity": humidity,
        "soil_moisture": soil_moisture,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "analysis": analysis,
    }


def store_reading(reading: dict):
    global latest_sensor, sensor_history
    latest_sensor = reading
    sensor_history.append(reading)
    if len(sensor_history) > MAX_HISTORY:
        sensor_history = sensor_history[-MAX_HISTORY:]


# ── Frontend Route ─────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


# ── API Routes ─────────────────────────────────────────────────────────────────

@app.route("/farm-api/healthz")
def health():
    return jsonify({"status": "ok"})


@app.route("/farm-api/sensor-data", methods=["GET"])
def get_sensor_data():
    global latest_sensor
    if latest_sensor is None:
        default = build_response(22.0, 60.0, 512)
        store_reading(default)
    return jsonify(latest_sensor)


@app.route("/farm-api/sensor-data", methods=["POST"])
def post_sensor_data():
    data = request.get_json(force=True, silent=True) or {}
    try:
        temperature = float(data["temperature"])
        humidity = float(data["humidity"])
        soil_moisture = int(data["soil_moisture"])
    except (KeyError, ValueError, TypeError) as exc:
        return jsonify({"error": f"Invalid payload: {exc}"}), 400

    reading = build_response(temperature, humidity, soil_moisture)
    store_reading(reading)
    return jsonify(reading)


@app.route("/farm-api/simulate", methods=["POST"])
def simulate():
    temperature = round(random.uniform(5, 45), 1)
    humidity = round(random.uniform(10, 100), 1)
    soil_moisture = random.randint(0, 1024)

    reading = build_response(temperature, humidity, soil_moisture)
    store_reading(reading)
    return jsonify(reading)


@app.route("/farm-api/history", methods=["GET"])
def get_history():
    return jsonify({"readings": sensor_history})


@app.route("/farm-api/crop-suggestions", methods=["GET"])
def get_crop_suggestions():
    """Return ranked crop suitability scores for current sensor conditions."""
    global latest_sensor
    if latest_sensor is None:
        default = build_response(22.0, 60.0, 512)
        store_reading(default)
    s = latest_sensor
    ranked = rank_crops(s["temperature"], s["humidity"], s["soil_moisture"])
    return jsonify({
        "temperature": s["temperature"],
        "humidity": s["humidity"],
        "soil_moisture": s["soil_moisture"],
        "crops": ranked,
    })


# ── Entry Point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"[Flask] Smart Farm running on port {port}")
    app.run(host="0.0.0.0", port=port, debug=False)

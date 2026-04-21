"""
Crop Advisor Module
Scores and ranks crops based on how well current soil, temperature,
and humidity conditions match each crop's ideal growing requirements.
All scoring is rule-based (no ML needed here) for full interpretability.
"""

# ── Crop definitions ──────────────────────────────────────────────────────────
# Each crop has ideal ranges for soil_moisture (0-1024), temperature (°C),
# and humidity (%). Weights control how much each factor matters for that crop.

CROPS = [
    {
        "name": "Rice",
        "emoji": "🌾",
        "soil_range": (600, 1024),
        "temp_range": (24, 35),
        "hum_range":  (70, 100),
        "weights": {"soil": 0.50, "temp": 0.30, "hum": 0.20},
        "notes": "Thrives in high moisture and warm, humid conditions.",
    },
    {
        "name": "Wheat",
        "emoji": "🌾",
        "soil_range": (300, 600),
        "temp_range": (10, 22),
        "hum_range":  (45, 75),
        "weights": {"soil": 0.40, "temp": 0.35, "hum": 0.25},
        "notes": "Prefers cool temperatures and moderate soil moisture.",
    },
    {
        "name": "Maize",
        "emoji": "🌽",
        "soil_range": (400, 700),
        "temp_range": (18, 30),
        "hum_range":  (50, 80),
        "weights": {"soil": 0.40, "temp": 0.35, "hum": 0.25},
        "notes": "Adaptable; needs moderate moisture and warm weather.",
    },
    {
        "name": "Tomato",
        "emoji": "🍅",
        "soil_range": (450, 750),
        "temp_range": (20, 28),
        "hum_range":  (55, 75),
        "weights": {"soil": 0.35, "temp": 0.40, "hum": 0.25},
        "notes": "Sensitive to extremes; prefers steady warmth.",
    },
    {
        "name": "Lettuce",
        "emoji": "🥬",
        "soil_range": (500, 800),
        "temp_range": (10, 20),
        "hum_range":  (55, 80),
        "weights": {"soil": 0.35, "temp": 0.35, "hum": 0.30},
        "notes": "Cool-season crop; bolts in high heat.",
    },
    {
        "name": "Pepper",
        "emoji": "🌶️",
        "soil_range": (350, 650),
        "temp_range": (22, 32),
        "hum_range":  (45, 70),
        "weights": {"soil": 0.35, "temp": 0.40, "hum": 0.25},
        "notes": "Loves warmth; tolerates drier soil than most vegetables.",
    },
    {
        "name": "Sorghum",
        "emoji": "🌿",
        "soil_range": (100, 400),
        "temp_range": (26, 40),
        "hum_range":  (25, 60),
        "weights": {"soil": 0.50, "temp": 0.30, "hum": 0.20},
        "notes": "Drought-resistant; ideal for dry, hot climates.",
    },
    {
        "name": "Millet",
        "emoji": "🌿",
        "soil_range": (80, 350),
        "temp_range": (25, 38),
        "hum_range":  (20, 55),
        "weights": {"soil": 0.50, "temp": 0.30, "hum": 0.20},
        "notes": "Extremely drought-tolerant; grows in poor soils.",
    },
    {
        "name": "Cotton",
        "emoji": "🌱",
        "soil_range": (300, 600),
        "temp_range": (25, 37),
        "hum_range":  (35, 65),
        "weights": {"soil": 0.35, "temp": 0.40, "hum": 0.25},
        "notes": "Needs long, warm growing season and moderate moisture.",
    },
    {
        "name": "Sugarcane",
        "emoji": "🎋",
        "soil_range": (700, 1024),
        "temp_range": (25, 38),
        "hum_range":  (70, 100),
        "weights": {"soil": 0.45, "temp": 0.35, "hum": 0.20},
        "notes": "High moisture and high temperature crop.",
    },
]


# ── Scoring helper ────────────────────────────────────────────────────────────

def _score_factor(value: float, low: float, high: float) -> float:
    """
    Returns a 0.0–1.0 score for how well `value` fits within [low, high].
    - Exactly within range → 1.0
    - Outside range, score decays linearly over a margin equal to the range width.
    """
    span = max(high - low, 1)
    if low <= value <= high:
        return 1.0
    elif value < low:
        drop = (low - value) / span
    else:
        drop = (value - high) / span
    return max(0.0, 1.0 - drop)


def rank_crops(temperature: float, humidity: float, soil_moisture: float) -> list[dict]:
    """
    Score every crop against the current sensor readings and return them
    sorted by descending suitability score.
    """
    results = []
    for crop in CROPS:
        w = crop["weights"]
        soil_score = _score_factor(soil_moisture, *crop["soil_range"])
        temp_score = _score_factor(temperature,   *crop["temp_range"])
        hum_score  = _score_factor(humidity,      *crop["hum_range"])

        overall = (
            w["soil"] * soil_score +
            w["temp"]  * temp_score +
            w["hum"]   * hum_score
        )

        results.append({
            "name":        crop["name"],
            "emoji":       crop["emoji"],
            "score":       round(overall * 100, 1),
            "soil_score":  round(soil_score * 100, 1),
            "temp_score":  round(temp_score * 100, 1),
            "hum_score":   round(hum_score * 100, 1),
            "notes":       crop["notes"],
            "ideal_soil":  f"{crop['soil_range'][0]}–{crop['soil_range'][1]}",
            "ideal_temp":  f"{crop['temp_range'][0]}–{crop['temp_range'][1]}°C",
            "ideal_hum":   f"{crop['hum_range'][0]}–{crop['hum_range'][1]}%",
        })

    results.sort(key=lambda x: x["score"], reverse=True)
    return results

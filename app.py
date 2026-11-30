import io
import os
import random
from flask import Flask, render_template, request, jsonify
from PIL import Image

from core.classifier import get_classifier
from core.care_engine import evaluate
from core.orchid_data import care_for

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

CLASSIFIER = get_classifier()


def simulate_sensors(ideal, rng=random):
    def around(bounds, spread, floor=0.0, ceiling=None):
        lo, hi = bounds
        value = rng.uniform(lo - spread, hi + spread)
        value = max(floor, value)
        if ceiling is not None:
            value = min(ceiling, value)
        return round(value, 1)
    return {
        "temp_c": around(ideal["temp_c"], 6, floor=-10.0),
        "humidity_pct": around(ideal["humidity_pct"], 18, ceiling=100.0),
        "light_lux": int(around(ideal["light_lux"], 8000)),
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400
    try:
        img = Image.open(io.BytesIO(request.files["image"].read()))
        img.load()
    except Exception:
        return jsonify({"error": "Invalid image file"}), 400

    pred = CLASSIFIER.predict(img)
    sensors = simulate_sensors(care_for(pred["species"]))
    care = evaluate(pred["species"], sensors)
    return jsonify({
        "prediction": pred,
        "species_info": {
            "display_name": care["display_name"],
            "description": care["description"],
            "difficulty": care["difficulty"],
        },
        "sensors": sensors,
        "care": care,
    })


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(
        debug=os.environ.get("FLASK_DEBUG") == "1",
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
    )

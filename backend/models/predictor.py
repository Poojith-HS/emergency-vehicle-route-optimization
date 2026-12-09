from datetime import datetime
from itertools import islice
from pathlib import Path

import joblib
import pandas as pd

MODEL_PATH = Path(__file__).resolve().parent / "traffic_model.joblib"

ROAD_TYPES = {
    "motorway": 1,
    "trunk": 2,
    "primary": 3,
    "secondary": 4,
    "tertiary": 5,
    "residential": 6,
    "unclassified": 7,
    "living_street": 8
}


def apply_ml_predictions(G):
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Trained model not found: {MODEL_PATH}")

    print("Loading Random Forest traffic prediction model...")
    saved = joblib.load(MODEL_PATH)
    model = saved["model"]

    now = datetime.now()
    hour = now.hour
    day = now.weekday()
    weather_code = 0

    edge_iterator = iter(G.edges(keys=True, data=True))
    processed = 0

    print("Predicting travel times for Bengaluru road network...")

    while True:
        batch = list(islice(edge_iterator, 20000))

        if not batch:
            break

        rows = []

        for u, v, key, data in batch:
            highway = data.get("highway", "unclassified")

            if isinstance(highway, list):
                highway = highway[0] if highway else "unclassified"

            road_code = ROAD_TYPES.get(str(highway), 7)
            length = float(data.get("length", 100))
            speed = float(data.get("speed_kph", 25))

            rows.append({
                "road_type_code": road_code,
                "road_length_m": length,
                "speed_limit_kph": speed,
                "hour": hour,
                "day_of_week": day,
                "weather_code": weather_code,
                "incident_level": 0
            })

        features = pd.DataFrame(rows, columns=saved["features"])
        predictions = model.predict(features)

        for edge, predicted_time in zip(batch, predictions):
            data = edge[3]
            data["base_travel_time"] = max(float(predicted_time), 1.0)
            data["travel_time"] = data["base_travel_time"]
            data["travel_time_source"] = "random_forest_prediction"

        processed += len(batch)

    print(f"ML predictions applied to {processed:,} road edges.")
    print(f"Prediction context: hour={hour}, weekday={day}, clear-weather assumption.")
    return processed

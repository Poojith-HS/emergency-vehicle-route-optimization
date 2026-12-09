from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score

ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = ROOT / "datasets" / "traffic_training_data.csv"
MODEL_PATH = Path(__file__).resolve().parent / "traffic_model.joblib"

FEATURES = [
    "road_type_code",
    "road_length_m",
    "speed_limit_kph",
    "hour",
    "day_of_week",
    "weather_code",
    "incident_level"
]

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


def generate_dataset(samples=6000):
    rng = np.random.default_rng(42)

    road_codes = rng.integers(1, 9, samples)
    lengths = rng.uniform(100, 5000, samples)
    speeds = rng.choice(
        [10, 20, 25, 30, 35, 40, 50, 60, 70, 80],
        samples
    )
    hours = rng.integers(0, 24, samples)
    weekdays = rng.integers(0, 7, samples)
    weather = rng.integers(0, 3, samples)
    incidents = rng.integers(0, 4, samples)

    peak = np.isin(hours, [8, 9, 10, 17, 18, 19, 20]).astype(float)
    weekday_factor = (weekdays < 5).astype(float)

    congestion = (
        1.0
        + 0.45 * peak * weekday_factor
        + 0.18 * weather
        + 0.35 * incidents
        + 0.015 * road_codes
    )

    base_time = lengths / (speeds * 1000 / 3600)
    noise = rng.normal(1.0, 0.08, samples)

    travel_time = np.maximum(
        base_time * congestion * noise,
        1.0
    )

    return pd.DataFrame({
        "road_type_code": road_codes,
        "road_length_m": lengths,
        "speed_limit_kph": speeds,
        "hour": hours,
        "day_of_week": weekdays,
        "weather_code": weather,
        "incident_level": incidents,
        "travel_time_seconds": travel_time
    })


def main():
    print("Generating simulated traffic dataset...")

    df = generate_dataset()
    DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATASET_PATH, index=False)

    X = df[FEATURES]
    y = df["travel_time_seconds"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42
    )

    print("Training Random Forest Regression model...")

    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=18,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    mae = mean_absolute_error(y_test, predictions)
    r2 = r2_score(y_test, predictions)

    joblib.dump({
        "model": model,
        "features": FEATURES,
        "road_types": ROAD_TYPES
    }, MODEL_PATH)

    print("\n" + "=" * 50)
    print("RANDOM FOREST TRAINING COMPLETED")
    print("=" * 50)
    print("Dataset rows:", len(df))
    print("Training rows:", len(X_train))
    print("Testing rows:", len(X_test))
    print(f"Mean Absolute Error: {mae:.2f} seconds")
    print(f"R2 Score: {r2:.4f}")
    print("Dataset:", DATASET_PATH)
    print("Model:", MODEL_PATH)


if __name__ == "__main__":
    main()

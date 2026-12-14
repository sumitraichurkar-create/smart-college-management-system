import json
import os
from datetime import datetime, timezone
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from ml_engine.generate_data import (
    DEFAULT_DATA_PATH,
    PRE_EXAM_FEATURES,
    TARGET_COLUMN,
    generate_synthetic_data,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_MODEL_PATH = os.path.join(BASE_DIR, "saved_models", "best_performance_model.joblib")
DEFAULT_METADATA_PATH = os.path.join(BASE_DIR, "saved_models", "model_metadata.json")


def train_and_evaluate_models(
    data_path: str = DEFAULT_DATA_PATH,
    model_path: str = DEFAULT_MODEL_PATH,
    metadata_path: str = DEFAULT_METADATA_PATH,
) -> dict:
    """
    Train Linear Regression, Random Forest Regressor, and Gradient Boosting Regressor
    strictly on pre-examination features, compare MAE, RMSE, and R2, and save the best model.
    """
    if not os.path.exists(data_path):
        generate_synthetic_data(output_path=data_path)

    df = pd.read_csv(data_path)

    # Explicit pre-exam feature slice prevents any target leakage
    X = df[PRE_EXAM_FEATURES].copy()
    y = df[TARGET_COLUMN].copy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    candidates = {
        "Linear Regression": LinearRegression(),
        "Random Forest Regressor": RandomForestRegressor(
            n_estimators=150, max_depth=10, random_state=42
        ),
        "Gradient Boosting Regressor": GradientBoostingRegressor(
            n_estimators=150, learning_rate=0.08, max_depth=4, random_state=42
        ),
    }

    results = []
    best_name = None
    best_model = None
    best_r2 = float("-inf")
    best_rmse = float("inf")

    for name, model in candidates.items():
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        mae = float(mean_absolute_error(y_test, preds))
        rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
        r2 = float(r2_score(y_test, preds))

        results.append(
            {
                "model_name": name,
                "mae": round(mae, 4),
                "rmse": round(rmse, 4),
                "r2": round(r2, 4),
            }
        )

        if (r2 > best_r2) or (r2 == best_r2 and rmse < best_rmse):
            best_r2 = r2
            best_rmse = rmse
            best_name = name
            best_model = model

    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    os.makedirs(os.path.dirname(metadata_path), exist_ok=True)

    artifact = {
        "model": best_model,
        "model_name": best_name,
        "features": PRE_EXAM_FEATURES,
    }
    joblib.dump(artifact, model_path)

    metadata = {
        "selected_model": best_name,
        "features": PRE_EXAM_FEATURES,
        "training_samples": int(len(X_train)),
        "testing_samples": int(len(X_test)),
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "comparison": results,
    }
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    return metadata


if __name__ == "__main__":
    summary = train_and_evaluate_models()
    print("Model Comparison Results:")
    for item in summary["comparison"]:
        print(
            f"  - {item['model_name']}: MAE={item['mae']}, RMSE={item['rmse']}, R2={item['r2']}"
        )
    print(f"Selected & Saved Model: {summary['selected_model']}")
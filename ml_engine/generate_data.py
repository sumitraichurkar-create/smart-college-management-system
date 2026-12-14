import os
import numpy as np
import pandas as pd

DEFAULT_DATA_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "data", "student_performance.csv"
)

PRE_EXAM_FEATURES = [
    "previous_exam_marks",
    "internal_marks",
    "assignment_score",
    "attendance_percentage",
]
TARGET_COLUMN = "future_exam_score"


def generate_synthetic_data(output_path: str = DEFAULT_DATA_PATH, n_samples: int = 1500, seed: int = 42) -> pd.DataFrame:
    """
    Generate realistic synthetic pre-examination student academic data.
    Strictly excludes any post-examination variables to prevent target leakage.
    """
    rng = np.random.default_rng(seed)

    # Latent academic consistency factor to produce realistic correlations
    consistency = rng.normal(loc=68.0, scale=14.0, size=n_samples)

    previous_exam_marks = np.clip(consistency + rng.normal(0, 8.0, n_samples), 15.0, 100.0)
    internal_marks = np.clip(consistency + rng.normal(2.0, 7.5, n_samples), 15.0, 100.0)
    assignment_score = np.clip(consistency + rng.normal(4.0, 9.0, n_samples), 20.0, 100.0)
    attendance_percentage = np.clip(rng.normal(78.0, 14.0, n_samples) + 0.15 * (consistency - 68.0), 30.0, 100.0)

    # Realistic non-linear relationship with attendance penalty below 65%
    attendance_penalty = np.where(attendance_percentage < 65.0, -0.18 * (65.0 - attendance_percentage), 0.0)
    noise = rng.normal(0.0, 4.5, n_samples)

    future_exam_score = (
        0.38 * previous_exam_marks
        + 0.34 * internal_marks
        + 0.16 * assignment_score
        + 0.12 * attendance_percentage
        + attendance_penalty
        + noise
    )
    future_exam_score = np.clip(future_exam_score, 0.0, 100.0)

    df = pd.DataFrame(
        {
            "previous_exam_marks": np.round(previous_exam_marks, 2),
            "internal_marks": np.round(internal_marks, 2),
            "assignment_score": np.round(assignment_score, 2),
            "attendance_percentage": np.round(attendance_percentage, 2),
            TARGET_COLUMN: np.round(future_exam_score, 2),
        }
    )

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    return df


if __name__ == "__main__":
    generated = generate_synthetic_data()
    print(f"Generated {len(generated)} synthetic records at: {DEFAULT_DATA_PATH}")
    print(generated.head())
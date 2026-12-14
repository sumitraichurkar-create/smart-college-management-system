import json
import os
import joblib
import pandas as pd
from flask import current_app
from app.extensions import db
from app.models import RiskThreshold, Prediction, FacultyReview

EXPECTED_FEATURES = [
    "previous_exam_marks",
    "internal_marks",
    "assignment_score",
    "attendance_percentage",
]


def load_model_artifact():
    model_path = current_app.config["MODEL_PATH"]
    if not os.path.exists(model_path):
        raise FileNotFoundError(
            "Trained ML model file was not found. Please run model training first."
        )
    artifact = joblib.load(model_path)
    if not isinstance(artifact, dict) or "model" not in artifact:
        raise ValueError("Saved model artifact is invalid or corrupted.")
    return artifact


def load_model_metadata():
    meta_path = current_app.config["MODEL_METADATA_PATH"]
    if not os.path.exists(meta_path):
        return None
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def classify_risk(predicted_score: float, attendance_pct: float, threshold: RiskThreshold):
    if predicted_score < threshold.high_risk_below:
        risk_level = "High"
    elif predicted_score < threshold.medium_risk_below:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    flagged = risk_level in ("High", "Medium") or attendance_pct < threshold.min_attendance_warning
    return risk_level, flagged


def predict_student_performance(
    student_id: int,
    course_id: int,
    previous_exam_marks: float,
    internal_marks: float,
    assignment_score: float,
    attendance_percentage: float,
    created_by: int = None,
    faculty_id_for_review: int = None,
) -> Prediction:
    """
    Predict future examination score strictly from pre-examination inputs,
    classify risk against database thresholds, and persist prediction history.
    """
    for val in (previous_exam_marks, internal_marks, assignment_score, attendance_percentage):
        if val < 0.0 or val > 100.0:
            raise ValueError("All pre-examination input features must be between 0 and 100.")

    artifact = load_model_artifact()
    model = artifact["model"]
    model_name = artifact.get("model_name", "Trained Regressor")

    features_df = pd.DataFrame(
        [
            {
                "previous_exam_marks": float(previous_exam_marks),
                "internal_marks": float(internal_marks),
                "assignment_score": float(assignment_score),
                "attendance_percentage": float(attendance_percentage),
            }
        ],
        columns=EXPECTED_FEATURES,
    )

    raw_pred = float(model.predict(features_df)[0])
    predicted_score = round(max(0.0, min(100.0, raw_pred)), 2)

    threshold = RiskThreshold.get_active()
    risk_level, flagged = classify_risk(predicted_score, attendance_percentage, threshold)

    prediction = Prediction(
        student_id=student_id,
        course_id=course_id,
        previous_exam_marks=previous_exam_marks,
        internal_marks=internal_marks,
        assignment_score=assignment_score,
        attendance_percentage=attendance_percentage,
        predicted_score=predicted_score,
        risk_level=risk_level,
        model_name=model_name,
        flagged_for_review=flagged,
        created_by=created_by,
    )
    db.session.add(prediction)
    db.session.flush()

    if flagged and faculty_id_for_review:
        review = FacultyReview(
            prediction_id=prediction.id,
            student_id=student_id,
            faculty_id=faculty_id_for_review,
            review_status="Pending",
            faculty_notes="Flagged automatically for manual faculty review.",
        )
        db.session.add(review)

    db.session.commit()
    return prediction
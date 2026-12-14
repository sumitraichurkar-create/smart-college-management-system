from app.models import Student, Course, Prediction
from ml_engine.generate_data import generate_synthetic_data, PRE_EXAM_FEATURES
from ml_engine.train_model import train_and_evaluate_models
from app.ml.service import predict_student_performance
from tests.conftest import login_as


def test_ml_training_and_prediction_no_leakage(app, client):
    data_path = app.config["DATA_PATH"]
    model_path = app.config["MODEL_PATH"]
    meta_path = app.config["MODEL_METADATA_PATH"]

    df = generate_synthetic_data(output_path=data_path, n_samples=300, seed=10)
    assert list(df.columns) == PRE_EXAM_FEATURES + ["future_exam_score"]
    assert "final_exam_marks" not in df.columns

    summary = train_and_evaluate_models(
        data_path=data_path, model_path=model_path, metadata_path=meta_path
    )
    assert len(summary["comparison"]) == 3
    assert summary["features"] == PRE_EXAM_FEATURES

    with app.app_context():
        sid = Student.query.filter_by(roll_number="TEST001").first().id
        cid = Course.query.filter_by(code="CS101").first().id

        low_student_pred = predict_student_performance(
            student_id=sid,
            course_id=cid,
            previous_exam_marks=35.0,
            internal_marks=38.0,
            assignment_score=40.0,
            attendance_percentage=55.0,
        )
        assert 0.0 <= low_student_pred.predicted_score <= 100.0
        assert low_student_pred.risk_level == "High"
        assert low_student_pred.flagged_for_review is True
        assert Prediction.query.count() == 1

    login_as(client, "faculty_t")
    dash_resp = client.get("/dashboard/faculty")
    assert dash_resp.status_code == 200
    assert b"Decision-Support Notice" in dash_resp.data
    assert b"TEST001" in dash_resp.data
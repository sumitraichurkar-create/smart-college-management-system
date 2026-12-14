from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from sqlalchemy.exc import SQLAlchemyError
from app.extensions import db
from app.models import Student, Course, Enrollment, Prediction, RiskThreshold, User
from app.decorators import role_required
from app.ml import ml_bp
from app.ml.service import predict_student_performance, load_model_metadata
from ml_engine.train_model import train_and_evaluate_models


@ml_bp.route("/predict", methods=["GET", "POST"])
@role_required("admin", "faculty")
def predict():
    students = Student.query.join(User).order_by(Student.roll_number.asc()).all()
    courses = Course.query.order_by(Course.code.asc()).all()
    latest_prediction = None

    if request.method == "POST":
        student_id = request.form.get("student_id", type=int)
        course_id = request.form.get("course_id", type=int)
        use_recorded = request.form.get("input_mode") == "recorded"

        if not student_id or not course_id:
            flash("Please select both a student and a course.", "danger")
            return render_template("ml/predict.html", students=students, courses=courses, prediction=None)

        student = db.get_or_404(Student, student_id)
        course = db.get_or_404(Course, course_id)

        if use_recorded:
            assess = student.get_latest_assessment(course.id)
            if not assess:
                flash("No assessment marks found for this student and course. Enter manual values or add marks first.", "warning")
                return render_template("ml/predict.html", students=students, courses=courses, prediction=None)
            prev_exam = assess.previous_exam_marks
            internal = assess.internal_marks
            assignment = assess.assignment_score
            att_pct = student.calculate_attendance_percentage(course.id)
        else:
            try:
                prev_exam = float(request.form.get("previous_exam_marks", 0))
                internal = float(request.form.get("internal_marks", 0))
                assignment = float(request.form.get("assignment_score", 0))
                att_pct = float(request.form.get("attendance_percentage", 0))
            except ValueError:
                flash("Please enter valid numeric scores between 0 and 100.", "danger")
                return render_template("ml/predict.html", students=students, courses=courses, prediction=None)

        try:
            reviewer_id = course.faculty_id or (current_user.id if current_user.role == "faculty" else None)
            latest_prediction = predict_student_performance(
                student_id=student.id,
                course_id=course.id,
                previous_exam_marks=prev_exam,
                internal_marks=internal,
                assignment_score=assignment,
                attendance_percentage=att_pct,
                created_by=current_user.id,
                faculty_id_for_review=reviewer_id,
            )
            flash("Prediction generated and saved to history.", "success")
        except (FileNotFoundError, ValueError) as exc:
            flash(str(exc), "danger")
        except SQLAlchemyError:
            db.session.rollback()
            flash("Database error while saving prediction.", "danger")

    return render_template(
        "ml/predict.html",
        students=students,
        courses=courses,
        prediction=latest_prediction,
    )


@ml_bp.route("/predict-batch", methods=["POST"])
@role_required("admin", "faculty")
def batch_predict():
    enrollments = Enrollment.query.filter_by(status="active").all()
    count = 0
    try:
        for enr in enrollments:
            assess = enr.student.get_latest_assessment(enr.course_id)
            if not assess:
                continue
            att_pct = enr.student.calculate_attendance_percentage(enr.course_id)
            reviewer_id = enr.course.faculty_id or (current_user.id if current_user.role == "faculty" else None)
            predict_student_performance(
                student_id=enr.student_id,
                course_id=enr.course_id,
                previous_exam_marks=assess.previous_exam_marks,
                internal_marks=assess.internal_marks,
                assignment_score=assess.assignment_score,
                attendance_percentage=att_pct,
                created_by=current_user.id,
                faculty_id_for_review=reviewer_id,
            )
            count += 1
        flash(f"Batch prediction completed for {count} enrolled record(s).", "success")
    except (FileNotFoundError, ValueError) as exc:
        flash(str(exc), "danger")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Error during batch prediction.", "danger")

    return redirect(url_for("ml.prediction_history"))


@ml_bp.route("/history")
@login_required
def prediction_history():
    query = Prediction.query
    if current_user.role == "student":
        if not current_user.student_profile:
            return render_template("ml/history.html", predictions=[])
        query = query.filter_by(student_id=current_user.student_profile.id)

    predictions = query.order_by(Prediction.created_at.desc(), Prediction.id.desc()).all()
    return render_template("ml/history.html", predictions=predictions)


@ml_bp.route("/thresholds", methods=["GET", "POST"])
@role_required("admin")
def manage_thresholds():
    threshold = RiskThreshold.get_active()
    if request.method == "POST":
        try:
            high_below = float(request.form.get("high_risk_below", 50))
            med_below = float(request.form.get("medium_risk_below", 70))
            min_att = float(request.form.get("min_attendance_warning", 75))

            if not (0 <= high_below < med_below <= 100) or not (0 <= min_att <= 100):
                flash("Thresholds must satisfy 0 <= High < Medium <= 100 and Attendance in 0-100.", "danger")
            else:
                new_t = RiskThreshold(
                    high_risk_below=high_below,
                    medium_risk_below=med_below,
                    min_attendance_warning=min_att,
                    updated_by=current_user.id,
                )
                db.session.add(new_t)
                db.session.commit()
                flash("Risk thresholds updated successfully.", "success")
                return redirect(url_for("ml.manage_thresholds"))
        except (ValueError, SQLAlchemyError):
            db.session.rollback()
            flash("Invalid threshold values provided.", "danger")

    return render_template("ml/thresholds.html", threshold=threshold)


@ml_bp.route("/model-info")
@role_required("admin", "faculty")
def model_info():
    metadata = load_model_metadata()
    return render_template("ml/model_info.html", metadata=metadata)


@ml_bp.route("/retrain", methods=["POST"])
@role_required("admin")
def retrain_model():
    try:
        metadata = train_and_evaluate_models(
            data_path=current_app.config["DATA_PATH"],
            model_path=current_app.config["MODEL_PATH"],
            metadata_path=current_app.config["MODEL_METADATA_PATH"],
        )
        flash(f"Model retrained successfully. Selected model: {metadata['selected_model']}", "success")
    except Exception as exc:
        flash(f"Training failed: {exc}", "danger")
    return redirect(url_for("ml.model_info"))
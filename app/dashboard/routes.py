from flask import render_template, redirect, url_for, flash, request
from flask_login import current_user, login_required
from sqlalchemy.exc import SQLAlchemyError
from app.extensions import db
from app.models import (
    User,
    Student,
    Course,
    Enrollment,
    Attendance,
    Assessment,
    Prediction,
    FacultyReview,
)
from app.decorators import role_required
from app.dashboard import dashboard_bp


@dashboard_bp.route("/")
def index():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))
    if current_user.role == "admin":
        return redirect(url_for("dashboard.admin_dashboard"))
    if current_user.role == "faculty":
        return redirect(url_for("dashboard.faculty_dashboard"))
    return redirect(url_for("dashboard.student_dashboard"))


@dashboard_bp.route("/dashboard/admin")
@role_required("admin")
def admin_dashboard():
    total_students = Student.query.count()
    total_faculty = User.query.filter_by(role="faculty").count()
    total_courses = Course.query.count()
    total_enrollments = Enrollment.query.filter_by(status="active").count()

    high_risk = Prediction.query.filter_by(risk_level="High").count()
    medium_risk = Prediction.query.filter_by(risk_level="Medium").count()
    low_risk = Prediction.query.filter_by(risk_level="Low").count()

    dept_rows = (
        db.session.query(Student.department, db.func.count(Student.id))
        .group_by(Student.department)
        .all()
    )
    dept_labels = [r[0] for r in dept_rows]
    dept_counts = [r[1] for r in dept_rows]

    recent_predictions = Prediction.query.order_by(Prediction.created_at.desc()).limit(8).all()

    return render_template(
        "dashboard/admin.html",
        total_students=total_students,
        total_faculty=total_faculty,
        total_courses=total_courses,
        total_enrollments=total_enrollments,
        risk_counts=[low_risk, medium_risk, high_risk],
        dept_labels=dept_labels,
        dept_counts=dept_counts,
        recent_predictions=recent_predictions,
    )


@dashboard_bp.route("/dashboard/faculty")
@role_required("faculty", "admin")
def faculty_dashboard():
    if current_user.role == "faculty":
        courses = Course.query.filter_by(faculty_id=current_user.id).order_by(Course.code).all()
        course_ids = [c.id for c in courses]
        flagged_predictions = (
            Prediction.query.filter(
                Prediction.flagged_for_review.is_(True),
                Prediction.course_id.in_(course_ids) if course_ids else True,
            )
            .order_by(Prediction.created_at.desc())
            .limit(20)
            .all()
        )
    else:
        courses = Course.query.order_by(Course.code).all()
        flagged_predictions = (
            Prediction.query.filter_by(flagged_for_review=True)
            .order_by(Prediction.created_at.desc())
            .limit(20)
            .all()
        )

    review_map = {}
    for pred in flagged_predictions:
        latest_rev = (
            FacultyReview.query.filter_by(prediction_id=pred.id)
            .order_by(FacultyReview.reviewed_at.desc())
            .first()
        )
        review_map[pred.id] = latest_rev

    course_labels = [c.code for c in courses]
    course_avg_scores = []
    for c in courses:
        assess_list = Assessment.query.filter_by(course_id=c.id).all()
        if assess_list:
            avg_int = round(sum(a.internal_marks for a in assess_list) / len(assess_list), 2)
        else:
            avg_int = 0.0
        course_avg_scores.append(avg_int)

    return render_template(
        "dashboard/faculty.html",
        courses=courses,
        flagged_predictions=flagged_predictions,
        review_map=review_map,
        course_labels=course_labels,
        course_avg_scores=course_avg_scores,
    )


@dashboard_bp.route("/dashboard/review/<int:prediction_id>", methods=["POST"])
@role_required("faculty", "admin")
def submit_review(prediction_id):
    prediction = db.get_or_404(Prediction, prediction_id)
    status = request.form.get("review_status", "Reviewed - No Action")
    notes = request.form.get("faculty_notes", "").strip()

    try:
        review = FacultyReview.query.filter_by(prediction_id=prediction.id).first()
        if review:
            review.review_status = status
            review.faculty_notes = notes
            review.faculty_id = current_user.id
        else:
            review = FacultyReview(
                prediction_id=prediction.id,
                student_id=prediction.student_id,
                faculty_id=current_user.id,
                review_status=status,
                faculty_notes=notes,
            )
            db.session.add(review)
        db.session.commit()
        flash("Manual faculty review saved.", "success")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Could not save faculty review.", "danger")

    return redirect(url_for("dashboard.faculty_dashboard"))


@dashboard_bp.route("/dashboard/student")
@role_required("student")
def student_dashboard():
    student = current_user.student_profile
    if not student:
        flash("Student profile is not linked to this account.", "warning")
        return render_template(
            "dashboard/student.html",
            student=None,
            overall_attendance=0,
            course_cards=[],
            predictions=[],
        )

    overall_attendance = student.calculate_attendance_percentage()
    course_cards = []
    for enr in student.enrollments:
        att = student.calculate_attendance_percentage(enr.course_id)
        assess = student.get_latest_assessment(enr.course_id)
        course_cards.append({"course": enr.course, "attendance": att, "assessment": assess})

    predictions = (
        Prediction.query.filter_by(student_id=student.id)
        .order_by(Prediction.created_at.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "dashboard/student.html",
        student=student,
        overall_attendance=overall_attendance,
        course_cards=course_cards,
        predictions=predictions,
    )
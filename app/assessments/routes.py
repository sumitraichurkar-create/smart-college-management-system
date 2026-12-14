from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy.exc import SQLAlchemyError
from app.extensions import db
from app.models import Assessment, Student, Course, User
from app.decorators import role_required
from app.assessments import assessments_bp
from app.assessments.forms import AssessmentForm


def _populate_assessment_choices(form):
    students = Student.query.join(User).order_by(Student.roll_number.asc()).all()
    courses = Course.query.order_by(Course.code.asc()).all()
    form.student_id.choices = [(s.id, f"{s.roll_number} - {s.user.full_name}") for s in students]
    form.course_id.choices = [(c.id, f"{c.code} - {c.name}") for c in courses]


@assessments_bp.route("/manage", methods=["GET", "POST"])
@role_required("admin", "faculty")
def manage_assessments():
    form = AssessmentForm()
    _populate_assessment_choices(form)

    if form.validate_on_submit():
        try:
            existing = Assessment.query.filter_by(
                student_id=form.student_id.data,
                course_id=form.course_id.data,
                academic_term=form.academic_term.data.strip(),
            ).first()

            if existing:
                existing.previous_exam_marks = form.previous_exam_marks.data
                existing.internal_marks = form.internal_marks.data
                existing.assignment_score = form.assignment_score.data
                existing.final_exam_marks = form.final_exam_marks.data
                existing.updated_by = current_user.id
                flash("Assessment marks updated for the selected term.", "success")
            else:
                assessment = Assessment(
                    student_id=form.student_id.data,
                    course_id=form.course_id.data,
                    academic_term=form.academic_term.data.strip(),
                    previous_exam_marks=form.previous_exam_marks.data,
                    internal_marks=form.internal_marks.data,
                    assignment_score=form.assignment_score.data,
                    final_exam_marks=form.final_exam_marks.data,
                    updated_by=current_user.id,
                )
                db.session.add(assessment)
                flash("New assessment record added successfully.", "success")

            db.session.commit()
            return redirect(url_for("assessments.manage_assessments"))
        except SQLAlchemyError:
            db.session.rollback()
            flash("Database error while saving assessment.", "danger")

    assessments = (
        Assessment.query.order_by(Assessment.updated_at.desc(), Assessment.id.desc()).all()
    )
    return render_template("assessments/manage.html", form=form, assessments=assessments)


@assessments_bp.route("/<int:assessment_id>/edit", methods=["GET", "POST"])
@role_required("admin", "faculty")
def edit_assessment(assessment_id):
    assessment = db.get_or_404(Assessment, assessment_id)
    form = AssessmentForm(obj=assessment)
    _populate_assessment_choices(form)

    if form.validate_on_submit():
        try:
            assessment.student_id = form.student_id.data
            assessment.course_id = form.course_id.data
            assessment.academic_term = form.academic_term.data.strip()
            assessment.previous_exam_marks = form.previous_exam_marks.data
            assessment.internal_marks = form.internal_marks.data
            assessment.assignment_score = form.assignment_score.data
            assessment.final_exam_marks = form.final_exam_marks.data
            assessment.updated_by = current_user.id
            db.session.commit()
            flash("Assessment updated successfully.", "success")
            return redirect(url_for("assessments.manage_assessments"))
        except SQLAlchemyError:
            db.session.rollback()
            flash("Failed to update assessment.", "danger")

    return render_template("assessments/edit.html", form=form, assessment=assessment)


@assessments_bp.route("/history")
@login_required
def assessment_history():
    course_id = request.args.get("course_id", type=int)
    query = Assessment.query

    if current_user.role == "student":
        if not current_user.student_profile:
            return render_template("assessments/history.html", assessments=[], courses=[], selected_course_id=None)
        query = query.filter_by(student_id=current_user.student_profile.id)

    if course_id:
        query = query.filter_by(course_id=course_id)

    assessments = query.order_by(Assessment.updated_at.desc(), Assessment.id.desc()).all()
    courses = Course.query.order_by(Course.code.asc()).all()
    return render_template(
        "assessments/history.html",
        assessments=assessments,
        courses=courses,
        selected_course_id=course_id,
    )
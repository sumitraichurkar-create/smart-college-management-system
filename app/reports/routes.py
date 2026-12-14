import csv
from io import StringIO, BytesIO
from flask import render_template, send_file, abort, current_app
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Student, Course, Enrollment, Prediction, User
from app.decorators import role_required
from app.reports import reports_bp
from app.reports.pdf_generator import generate_student_report_pdf, generate_course_report_pdf


def _build_student_report_data(student):
    course_rows = []
    for enr in student.enrollments:
        att_pct = student.calculate_attendance_percentage(enr.course_id)
        assess = student.get_latest_assessment(enr.course_id)
        course_rows.append(
            {
                "course": enr.course,
                "attendance_pct": att_pct,
                "assessment": assess,
            }
        )
    predictions = (
        Prediction.query.filter_by(student_id=student.id)
        .order_by(Prediction.created_at.desc())
        .limit(10)
        .all()
    )
    return course_rows, predictions


def _build_course_report_data(course):
    student_rows = []
    enrollments = (
        Enrollment.query.filter_by(course_id=course.id)
        .join(Student)
        .order_by(Student.roll_number.asc())
        .all()
    )
    for enr in enrollments:
        att_pct = enr.student.calculate_attendance_percentage(course.id)
        assess = enr.student.get_latest_assessment(course.id)
        student_rows.append(
            {
                "student": enr.student,
                "attendance_pct": att_pct,
                "assessment": assess,
            }
        )
    return student_rows


@reports_bp.route("/")
@login_required
def index():
    if current_user.role == "student":
        students = [current_user.student_profile] if current_user.student_profile else []
        courses = []
    else:
        students = Student.query.join(User).order_by(Student.roll_number.asc()).all()
        courses = Course.query.order_by(Course.code.asc()).all()
    return render_template("reports/index.html", students=students, courses=courses)


@reports_bp.route("/student/<int:student_id>")
@login_required
def student_report(student_id):
    student = db.get_or_404(Student, student_id)
    if current_user.role == "student":
        if not current_user.student_profile or current_user.student_profile.id != student.id:
            abort(403)

    course_rows, predictions = _build_student_report_data(student)
    chart_labels = [r["course"].code for r in course_rows]
    chart_attendance = [r["attendance_pct"] for r in course_rows]
    chart_internal = [r["assessment"].internal_marks if r["assessment"] else 0 for r in course_rows]
    chart_assignment = [r["assessment"].assignment_score if r["assessment"] else 0 for r in course_rows]

    return render_template(
        "reports/student_report.html",
        student=student,
        course_rows=course_rows,
        predictions=predictions,
        chart_labels=chart_labels,
        chart_attendance=chart_attendance,
        chart_internal=chart_internal,
        chart_assignment=chart_assignment,
    )


@reports_bp.route("/course/<int:course_id>")
@role_required("admin", "faculty")
def course_report(course_id):
    course = db.get_or_404(Course, course_id)
    student_rows = _build_course_report_data(course)

    chart_labels = [r["student"].roll_number for r in student_rows]
    chart_attendance = [r["attendance_pct"] for r in student_rows]
    chart_internal = [r["assessment"].internal_marks if r["assessment"] else 0 for r in student_rows]

    return render_template(
        "reports/course_report.html",
        course=course,
        student_rows=student_rows,
        chart_labels=chart_labels,
        chart_attendance=chart_attendance,
        chart_internal=chart_internal,
    )


@reports_bp.route("/student/<int:student_id>/pdf")
@login_required
def export_student_pdf(student_id):
    student = db.get_or_404(Student, student_id)
    if current_user.role == "student":
        if not current_user.student_profile or current_user.student_profile.id != student.id:
            abort(403)

    course_rows, predictions = _build_student_report_data(student)
    disclaimer = current_app.jinja_env.globals.get("ai_disclaimer", "")
    # Retrieve injected disclaimer cleanly from app context processor
    from app import AI_DISCLAIMER_TEXT

    pdf_buffer = generate_student_report_pdf(student, course_rows, predictions, AI_DISCLAIMER_TEXT or disclaimer)
    return send_file(
        pdf_buffer,
        as_attachment=True,
        download_name=f"student_report_{student.roll_number}.pdf",
        mimetype="application/pdf",
    )


@reports_bp.route("/student/<int:student_id>/csv")
@login_required
def export_student_csv(student_id):
    student = db.get_or_404(Student, student_id)
    if current_user.role == "student":
        if not current_user.student_profile or current_user.student_profile.id != student.id:
            abort(403)

    course_rows, _ = _build_student_report_data(student)
    si = StringIO()
    writer = csv.writer(si)
    writer.writerow(["Roll Number", "Student Name", "Course Code", "Course Name", "Attendance %", "Previous Exam", "Internal Marks", "Assignment Score", "Final Exam"])
    for r in course_rows:
        a = r["assessment"]
        writer.writerow(
            [
                student.roll_number,
                student.user.full_name,
                r["course"].code,
                r["course"].name,
                r["attendance_pct"],
                a.previous_exam_marks if a else "",
                a.internal_marks if a else "",
                a.assignment_score if a else "",
                a.final_exam_marks if (a and a.final_exam_marks is not None) else "",
            ]
        )

    mem = BytesIO(si.getvalue().encode("utf-8"))
    mem.seek(0)
    return send_file(
        mem,
        as_attachment=True,
        download_name=f"student_report_{student.roll_number}.csv",
        mimetype="text/csv",
    )


@reports_bp.route("/course/<int:course_id>/pdf")
@role_required("admin", "faculty")
def export_course_pdf(course_id):
    course = db.get_or_404(Course, course_id)
    student_rows = _build_course_report_data(course)
    pdf_buffer = generate_course_report_pdf(course, student_rows)
    return send_file(
        pdf_buffer,
        as_attachment=True,
        download_name=f"course_report_{course.code}.pdf",
        mimetype="application/pdf",
    )


@reports_bp.route("/course/<int:course_id>/csv")
@role_required("admin", "faculty")
def export_course_csv(course_id):
    course = db.get_or_404(Course, course_id)
    student_rows = _build_course_report_data(course)
    si = StringIO()
    writer = csv.writer(si)
    writer.writerow(["Course Code", "Roll Number", "Student Name", "Attendance %", "Previous Exam", "Internal Marks", "Assignment Score"])
    for r in student_rows:
        a = r["assessment"]
        writer.writerow(
            [
                course.code,
                r["student"].roll_number,
                r["student"].user.full_name,
                r["attendance_pct"],
                a.previous_exam_marks if a else "",
                a.internal_marks if a else "",
                a.assignment_score if a else "",
            ]
        )

    mem = BytesIO(si.getvalue().encode("utf-8"))
    mem.seek(0)
    return send_file(
        mem,
        as_attachment=True,
        download_name=f"course_report_{course.code}.csv",
        mimetype="text/csv",
    )
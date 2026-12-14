from datetime import date, datetime
from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy.exc import SQLAlchemyError
from app.extensions import db
from app.models import Attendance, Course, Enrollment, Student, User
from app.decorators import role_required
from app.attendance import attendance_bp


@attendance_bp.route("/mark", methods=["GET", "POST"])
@role_required("admin", "faculty")
def mark_attendance():
    courses = Course.query.order_by(Course.code.asc()).all()
    selected_course_id = request.values.get("course_id", type=int)
    date_str = request.values.get("attendance_date", date.today().isoformat())

    try:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        selected_date = date.today()

    if not selected_course_id and courses:
        selected_course_id = courses[0].id

    if request.method == "POST" and selected_course_id:
        enrollments = (
            Enrollment.query.filter_by(course_id=selected_course_id, status="active")
            .join(Student)
            .all()
        )
        try:
            saved_count = 0
            for enr in enrollments:
                status_val = request.form.get(f"status_{enr.student_id}")
                remarks_val = request.form.get(f"remarks_{enr.student_id}", "").strip()
                if status_val not in ("Present", "Absent", "Late"):
                    continue

                record = Attendance.query.filter_by(
                    student_id=enr.student_id,
                    course_id=selected_course_id,
                    date=selected_date,
                ).first()
                if record:
                    record.status = status_val
                    record.remarks = remarks_val or None
                    record.marked_by = current_user.id
                else:
                    record = Attendance(
                        student_id=enr.student_id,
                        course_id=selected_course_id,
                        date=selected_date,
                        status=status_val,
                        remarks=remarks_val or None,
                        marked_by=current_user.id,
                    )
                    db.session.add(record)
                saved_count += 1

            db.session.commit()
            flash(f"Attendance saved for {saved_count} student(s) on {selected_date}.", "success")
            return redirect(
                url_for(
                    "attendance.mark_attendance",
                    course_id=selected_course_id,
                    attendance_date=selected_date.isoformat(),
                )
            )
        except SQLAlchemyError:
            db.session.rollback()
            flash("Error saving attendance records.", "danger")

    enrolled_students = []
    existing_map = {}
    if selected_course_id:
        enrolled_students = (
            Student.query.join(Enrollment)
            .join(User)
            .filter(Enrollment.course_id == selected_course_id, Enrollment.status == "active")
            .order_by(Student.roll_number.asc())
            .all()
        )
        existing_records = Attendance.query.filter_by(
            course_id=selected_course_id, date=selected_date
        ).all()
        existing_map = {rec.student_id: rec for rec in existing_records}

    return render_template(
        "attendance/mark.html",
        courses=courses,
        selected_course_id=selected_course_id,
        selected_date=selected_date.isoformat(),
        enrolled_students=enrolled_students,
        existing_map=existing_map,
    )


@attendance_bp.route("/reports")
@login_required
def attendance_reports():
    courses = Course.query.order_by(Course.code.asc()).all()
    selected_course_id = request.args.get("course_id", type=int)

    if current_user.role == "student":
        students = [current_user.student_profile] if current_user.student_profile else []
    else:
        students = Student.query.join(User).order_by(Student.roll_number.asc()).all()

    student_summaries = []
    for stu in students:
        records_query = Attendance.query.filter_by(student_id=stu.id)
        if selected_course_id:
            records_query = records_query.filter_by(course_id=selected_course_id)
        records = records_query.all()
        total = len(records)
        present = sum(1 for r in records if r.status == "Present")
        late = sum(1 for r in records if r.status == "Late")
        absent = sum(1 for r in records if r.status == "Absent")
        pct = stu.calculate_attendance_percentage(selected_course_id)
        student_summaries.append(
            {
                "student": stu,
                "total": total,
                "present": present,
                "late": late,
                "absent": absent,
                "percentage": pct,
            }
        )

    course_summaries = []
    if current_user.role in ("admin", "faculty"):
        for course in courses:
            recs = Attendance.query.filter_by(course_id=course.id).all()
            total = len(recs)
            if total == 0:
                avg_pct = 0.0
            else:
                score = sum(1.0 if r.status == "Present" else (0.5 if r.status == "Late" else 0.0) for r in recs)
                avg_pct = round((score / total) * 100.0, 2)
            course_summaries.append(
                {"course": course, "total_entries": total, "avg_percentage": avg_pct}
            )

    return render_template(
        "attendance/report.html",
        courses=courses,
        selected_course_id=selected_course_id,
        student_summaries=student_summaries,
        course_summaries=course_summaries,
    )
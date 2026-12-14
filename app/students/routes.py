from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from sqlalchemy.exc import SQLAlchemyError
from app.extensions import db
from app.models import User, Student, Course, Enrollment
from app.decorators import role_required
from app.students import students_bp
from app.students.forms import StudentForm, CourseForm, EnrollmentForm


@students_bp.route("/")
@role_required("admin", "faculty")
def list_students():
    search = request.args.get("search", "").strip()
    department = request.args.get("department", "").strip()
    semester = request.args.get("semester", "").strip()

    query = Student.query.join(User, Student.user_id == User.id)
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (User.full_name.ilike(pattern))
            | (Student.roll_number.ilike(pattern))
            | (User.email.ilike(pattern))
        )
    if department:
        query = query.filter(Student.department == department)
    if semester.isdigit():
        query = query.filter(Student.semester == int(semester))

    students = query.order_by(Student.roll_number.asc()).all()
    departments = [
        d[0] for d in db.session.query(Student.department).distinct().order_by(Student.department).all()
    ]
    return render_template(
        "students/list.html",
        students=students,
        departments=departments,
        search=search,
        selected_department=department,
        selected_semester=semester,
    )


@students_bp.route("/add", methods=["GET", "POST"])
@role_required("admin")
def add_student():
    form = StudentForm()
    if form.validate_on_submit():
        if not form.password.data:
            flash("Password is required when creating a new student.", "danger")
            return render_template("students/form.html", form=form, title="Add Student")

        if User.query.filter_by(username=form.username.data.strip()).first():
            flash("Username already exists.", "danger")
            return render_template("students/form.html", form=form, title="Add Student")
        if User.query.filter_by(email=form.email.data.strip()).first():
            flash("Email already exists.", "danger")
            return render_template("students/form.html", form=form, title="Add Student")
        if Student.query.filter_by(roll_number=form.roll_number.data.strip().upper()).first():
            flash("Roll number already exists.", "danger")
            return render_template("students/form.html", form=form, title="Add Student")

        try:
            user = User(
                username=form.username.data.strip(),
                email=form.email.data.strip(),
                full_name=form.full_name.data.strip(),
                role="student",
            )
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.flush()

            student = Student(
                user_id=user.id,
                roll_number=form.roll_number.data.strip().upper(),
                department=form.department.data.strip(),
                semester=form.semester.data,
                phone=form.phone.data.strip() if form.phone.data else None,
                date_of_birth=form.date_of_birth.data,
                address=form.address.data.strip() if form.address.data else None,
            )
            db.session.add(student)
            db.session.commit()
            flash("Student created successfully.", "success")
            return redirect(url_for("students.list_students"))
        except SQLAlchemyError:
            db.session.rollback()
            flash("Database error while adding student.", "danger")

    return render_template("students/form.html", form=form, title="Add Student")


@students_bp.route("/<int:student_id>")
@login_required
def view_student(student_id):
    student = db.get_or_404(Student, student_id)
    if current_user.role == "student":
        if not current_user.student_profile or current_user.student_profile.id != student.id:
            abort(403)

    overall_attendance = student.calculate_attendance_percentage()
    course_summaries = []
    for enr in student.enrollments:
        att_pct = student.calculate_attendance_percentage(enr.course_id)
        latest_assess = student.get_latest_assessment(enr.course_id)
        course_summaries.append(
            {
                "course": enr.course,
                "status": enr.status,
                "attendance_pct": att_pct,
                "latest_assessment": latest_assess,
            }
        )

    return render_template(
        "students/detail.html",
        student=student,
        overall_attendance=overall_attendance,
        course_summaries=course_summaries,
    )


@students_bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def edit_student(student_id):
    student = db.get_or_404(Student, student_id)
    form = StudentForm(
        full_name=student.user.full_name,
        username=student.user.username,
        email=student.user.email,
        roll_number=student.roll_number,
        department=student.department,
        semester=student.semester,
        phone=student.phone,
        date_of_birth=student.date_of_birth,
        address=student.address,
    )

    if form.validate_on_submit():
        dup_user = User.query.filter(
            (User.username == form.username.data.strip()) & (User.id != student.user_id)
        ).first()
        dup_email = User.query.filter(
            (User.email == form.email.data.strip()) & (User.id != student.user_id)
        ).first()
        dup_roll = Student.query.filter(
            (Student.roll_number == form.roll_number.data.strip().upper()) & (Student.id != student.id)
        ).first()

        if dup_user or dup_email or dup_roll:
            flash("Username, email, or roll number conflicts with another record.", "danger")
            return render_template("students/form.html", form=form, title="Edit Student", student=student)

        try:
            student.user.full_name = form.full_name.data.strip()
            student.user.username = form.username.data.strip()
            student.user.email = form.email.data.strip()
            if form.password.data:
                student.user.set_password(form.password.data)

            student.roll_number = form.roll_number.data.strip().upper()
            student.department = form.department.data.strip()
            student.semester = form.semester.data
            student.phone = form.phone.data.strip() if form.phone.data else None
            student.date_of_birth = form.date_of_birth.data
            student.address = form.address.data.strip() if form.address.data else None

            db.session.commit()
            flash("Student updated successfully.", "success")
            return redirect(url_for("students.view_student", student_id=student.id))
        except SQLAlchemyError:
            db.session.rollback()
            flash("Error updating student record.", "danger")

    return render_template("students/form.html", form=form, title="Edit Student", student=student)


@students_bp.route("/<int:student_id>/delete", methods=["POST"])
@role_required("admin")
def delete_student(student_id):
    student = db.get_or_404(Student, student_id)
    try:
        user = student.user
        db.session.delete(user)
        db.session.commit()
        flash("Student deleted successfully.", "info")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Could not delete student.", "danger")
    return redirect(url_for("students.list_students"))


@students_bp.route("/courses")
@login_required
def list_courses():
    courses = Course.query.order_by(Course.code.asc()).all()
    return render_template("students/courses.html", courses=courses)


def _populate_faculty_choices(form):
    faculty_users = User.query.filter_by(role="faculty").order_by(User.full_name).all()
    form.faculty_id.choices = [(0, "-- Unassigned --")] + [
        (u.id, f"{u.full_name} ({u.username})") for u in faculty_users
    ]


@students_bp.route("/courses/add", methods=["GET", "POST"])
@role_required("admin")
def add_course():
    form = CourseForm()
    _populate_faculty_choices(form)

    if form.validate_on_submit():
        code = form.code.data.strip().upper()
        if Course.query.filter_by(code=code).first():
            flash("Course code already exists.", "danger")
            return render_template("students/course_form.html", form=form, title="Add Course")

        try:
            course = Course(
                code=code,
                name=form.name.data.strip(),
                department=form.department.data.strip(),
                semester=form.semester.data,
                credits=form.credits.data,
                faculty_id=form.faculty_id.data if form.faculty_id.data and form.faculty_id.data > 0 else None,
                description=form.description.data.strip() if form.description.data else None,
            )
            db.session.add(course)
            db.session.commit()
            flash("Course created successfully.", "success")
            return redirect(url_for("students.list_courses"))
        except SQLAlchemyError:
            db.session.rollback()
            flash("Database error while creating course.", "danger")

    return render_template("students/course_form.html", form=form, title="Add Course")


@students_bp.route("/courses/<int:course_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def edit_course(course_id):
    course = db.get_or_404(Course, course_id)
    form = CourseForm(
        code=course.code,
        name=course.name,
        department=course.department,
        semester=course.semester,
        credits=course.credits,
        faculty_id=course.faculty_id or 0,
        description=course.description,
    )
    _populate_faculty_choices(form)

    if form.validate_on_submit():
        code = form.code.data.strip().upper()
        dup = Course.query.filter((Course.code == code) & (Course.id != course.id)).first()
        if dup:
            flash("Another course already uses this code.", "danger")
            return render_template("students/course_form.html", form=form, title="Edit Course", course=course)

        try:
            course.code = code
            course.name = form.name.data.strip()
            course.department = form.department.data.strip()
            course.semester = form.semester.data
            course.credits = form.credits.data
            course.faculty_id = form.faculty_id.data if form.faculty_id.data and form.faculty_id.data > 0 else None
            course.description = form.description.data.strip() if form.description.data else None
            db.session.commit()
            flash("Course updated successfully.", "success")
            return redirect(url_for("students.list_courses"))
        except SQLAlchemyError:
            db.session.rollback()
            flash("Error updating course.", "danger")

    return render_template("students/course_form.html", form=form, title="Edit Course", course=course)


@students_bp.route("/courses/<int:course_id>/delete", methods=["POST"])
@role_required("admin")
def delete_course(course_id):
    course = db.get_or_404(Course, course_id)
    try:
        db.session.delete(course)
        db.session.commit()
        flash("Course deleted successfully.", "info")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Could not delete course.", "danger")
    return redirect(url_for("students.list_courses"))


@students_bp.route("/enrollments", methods=["GET", "POST"])
@role_required("admin", "faculty")
def manage_enrollments():
    form = EnrollmentForm()
    students = Student.query.join(User).order_by(Student.roll_number).all()
    courses = Course.query.order_by(Course.code).all()
    form.student_id.choices = [(s.id, f"{s.roll_number} - {s.user.full_name}") for s in students]
    form.course_id.choices = [(c.id, f"{c.code} - {c.name}") for c in courses]

    if form.validate_on_submit():
        existing = Enrollment.query.filter_by(
            student_id=form.student_id.data, course_id=form.course_id.data
        ).first()
        if existing:
            existing.status = form.status.data
            db.session.commit()
            flash("Enrollment status updated.", "info")
        else:
            try:
                enr = Enrollment(
                    student_id=form.student_id.data,
                    course_id=form.course_id.data,
                    status=form.status.data,
                )
                db.session.add(enr)
                db.session.commit()
                flash("Student enrolled successfully.", "success")
            except SQLAlchemyError:
                db.session.rollback()
                flash("Could not enroll student.", "danger")
        return redirect(url_for("students.manage_enrollments"))

    enrollments = (
        Enrollment.query.join(Student)
        .join(Course)
        .order_by(Course.code.asc(), Student.roll_number.asc())
        .all()
    )
    return render_template("students/enrollments.html", form=form, enrollments=enrollments)


@students_bp.route("/enrollments/<int:enrollment_id>/delete", methods=["POST"])
@role_required("admin", "faculty")
def delete_enrollment(enrollment_id):
    enrollment = db.get_or_404(Enrollment, enrollment_id)
    try:
        db.session.delete(enrollment)
        db.session.commit()
        flash("Enrollment removed.", "info")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Error removing enrollment.", "danger")
    return redirect(url_for("students.manage_enrollments"))
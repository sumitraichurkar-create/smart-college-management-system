from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False, index=True)  # admin, faculty, student
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    student_profile = db.relationship(
        "Student", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    taught_courses = db.relationship("Course", back_populates="faculty")
    faculty_reviews = db.relationship("FacultyReview", back_populates="faculty")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<User {self.username} ({self.role})>"


class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    roll_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    department = db.Column(db.String(100), nullable=False, index=True)
    semester = db.Column(db.Integer, nullable=False, default=1)
    phone = db.Column(db.String(20), nullable=True)
    date_of_birth = db.Column(db.Date, nullable=True)
    address = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    user = db.relationship("User", back_populates="student_profile")
    enrollments = db.relationship(
        "Enrollment", back_populates="student", cascade="all, delete-orphan"
    )
    attendances = db.relationship(
        "Attendance", back_populates="student", cascade="all, delete-orphan"
    )
    assessments = db.relationship(
        "Assessment", back_populates="student", cascade="all, delete-orphan"
    )
    predictions = db.relationship(
        "Prediction", back_populates="student", cascade="all, delete-orphan"
    )
    faculty_reviews = db.relationship(
        "FacultyReview", back_populates="student", cascade="all, delete-orphan"
    )

    def calculate_attendance_percentage(self, course_id=None) -> float:
        query = Attendance.query.filter_by(student_id=self.id)
        if course_id is not None:
            query = query.filter_by(course_id=course_id)
        records = query.all()
        if not records:
            return 0.0
        score = 0.0
        for rec in records:
            if rec.status == "Present":
                score += 1.0
            elif rec.status == "Late":
                score += 0.5
        return round((score / len(records)) * 100.0, 2)

    def get_latest_assessment(self, course_id=None):
        query = Assessment.query.filter_by(student_id=self.id)
        if course_id is not None:
            query = query.filter_by(course_id=course_id)
        return query.order_by(Assessment.updated_at.desc(), Assessment.id.desc()).first()

    def __repr__(self) -> str:
        return f"<Student {self.roll_number}>"


class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    department = db.Column(db.String(100), nullable=False, index=True)
    semester = db.Column(db.Integer, nullable=False, default=1)
    credits = db.Column(db.Integer, nullable=False, default=3)
    faculty_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    faculty = db.relationship("User", back_populates="taught_courses")
    enrollments = db.relationship(
        "Enrollment", back_populates="course", cascade="all, delete-orphan"
    )
    attendances = db.relationship(
        "Attendance", back_populates="course", cascade="all, delete-orphan"
    )
    assessments = db.relationship(
        "Assessment", back_populates="course", cascade="all, delete-orphan"
    )
    predictions = db.relationship(
        "Prediction", back_populates="course", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Course {self.code}: {self.name}>"


class Enrollment(db.Model):
    __tablename__ = "enrollments"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="active")
    enrolled_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    student = db.relationship("Student", back_populates="enrollments")
    course = db.relationship("Course", back_populates="enrollments")

    __table_args__ = (
        db.UniqueConstraint("student_id", "course_id", name="uq_student_course_enrollment"),
    )


class Attendance(db.Model):
    __tablename__ = "attendance"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(10), nullable=False)  # Present, Absent, Late
    marked_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    remarks = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    student = db.relationship("Student", back_populates="attendances")
    course = db.relationship("Course", back_populates="attendances")
    marker = db.relationship("User", foreign_keys=[marked_by])

    __table_args__ = (
        db.UniqueConstraint("student_id", "course_id", "date", name="uq_attendance_student_course_date"),
    )


class Assessment(db.Model):
    __tablename__ = "assessments"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    academic_term = db.Column(db.String(50), nullable=False, default="2026-Spring")
    previous_exam_marks = db.Column(db.Float, nullable=False, default=0.0)
    internal_marks = db.Column(db.Float, nullable=False, default=0.0)
    assignment_score = db.Column(db.Float, nullable=False, default=0.0)
    final_exam_marks = db.Column(db.Float, nullable=True)
    updated_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    student = db.relationship("Student", back_populates="assessments")
    course = db.relationship("Course", back_populates="assessments")
    updater = db.relationship("User", foreign_keys=[updated_by])


class RiskThreshold(db.Model):
    __tablename__ = "risk_thresholds"

    id = db.Column(db.Integer, primary_key=True)
    high_risk_below = db.Column(db.Float, nullable=False, default=50.0)
    medium_risk_below = db.Column(db.Float, nullable=False, default=70.0)
    min_attendance_warning = db.Column(db.Float, nullable=False, default=75.0)
    updated_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    updater = db.relationship("User", foreign_keys=[updated_by])

    @classmethod
    def get_active(cls):
        threshold = cls.query.order_by(cls.id.desc()).first()
        if threshold is None:
            return cls(
                high_risk_below=50.0,
                medium_risk_below=70.0,
                min_attendance_warning=75.0,
            )
        return threshold


class Prediction(db.Model):
    __tablename__ = "predictions"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    previous_exam_marks = db.Column(db.Float, nullable=False)
    internal_marks = db.Column(db.Float, nullable=False)
    assignment_score = db.Column(db.Float, nullable=False)
    attendance_percentage = db.Column(db.Float, nullable=False)
    predicted_score = db.Column(db.Float, nullable=False)
    risk_level = db.Column(db.String(20), nullable=False)  # Low, Medium, High
    model_name = db.Column(db.String(100), nullable=False)
    flagged_for_review = db.Column(db.Boolean, default=False, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    student = db.relationship("Student", back_populates="predictions")
    course = db.relationship("Course", back_populates="predictions")
    creator = db.relationship("User", foreign_keys=[created_by])
    reviews = db.relationship(
        "FacultyReview", back_populates="prediction", cascade="all, delete-orphan"
    )


class FacultyReview(db.Model):
    __tablename__ = "faculty_reviews"

    id = db.Column(db.Integer, primary_key=True)
    prediction_id = db.Column(db.Integer, db.ForeignKey("predictions.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    faculty_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    review_status = db.Column(db.String(40), nullable=False, default="Pending")
    faculty_notes = db.Column(db.Text, nullable=True)
    reviewed_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    prediction = db.relationship("Prediction", back_populates="reviews")
    student = db.relationship("Student", back_populates="faculty_reviews")
    faculty = db.relationship("User", back_populates="faculty_reviews")
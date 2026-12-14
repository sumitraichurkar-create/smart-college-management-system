import pytest
from config import TestConfig
from app import create_app
from app.extensions import db
from app.models import User, Student, Course, Enrollment, RiskThreshold


@pytest.fixture
def app(tmp_path):
    class TempTestConfig(TestConfig):
        MODEL_PATH = str(tmp_path / "best_model.joblib")
        MODEL_METADATA_PATH = str(tmp_path / "metadata.json")
        DATA_PATH = str(tmp_path / "synthetic.csv")

    flask_app = create_app(TempTestConfig)
    with flask_app.app_context():
        db.create_all()

        admin = User(username="admin_t", email="admin@test.edu", full_name="Admin Test", role="admin")
        admin.set_password("pass123")
        faculty = User(username="faculty_t", email="faculty@test.edu", full_name="Faculty Test", role="faculty")
        faculty.set_password("pass123")
        stu_user = User(username="student_t", email="student@test.edu", full_name="Student Test", role="student")
        stu_user.set_password("pass123")
        db.session.add_all([admin, faculty, stu_user])
        db.session.flush()

        student = Student(
            user_id=stu_user.id,
            roll_number="TEST001",
            department="Computer Science",
            semester=4,
        )
        course = Course(
            code="CS101",
            name="Intro to CS",
            department="Computer Science",
            semester=4,
            credits=3,
            faculty_id=faculty.id,
        )
        db.session.add_all([student, course])
        db.session.flush()

        db.session.add(Enrollment(student_id=student.id, course_id=course.id, status="active"))
        db.session.add(RiskThreshold(high_risk_below=50.0, medium_risk_below=70.0, min_attendance_warning=75.0))
        db.session.commit()

        yield flask_app

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login_as(client, username, password="pass123"):
    return client.post(
        "/auth/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )
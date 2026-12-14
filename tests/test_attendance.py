from datetime import date, timedelta
from app.models import Student, Course
from tests.conftest import login_as


def test_faculty_mark_attendance_and_percentage(client, app):
    login_as(client, "faculty_t")
    with app.app_context():
        student = Student.query.filter_by(roll_number="TEST001").first()
        course = Course.query.filter_by(code="CS101").first()
        sid, cid = student.id, course.id

    statuses = ["Present", "Present", "Present", "Absent"]
    for idx, st in enumerate(statuses):
        day = (date.today() - timedelta(days=idx + 1)).isoformat()
        resp = client.post(
            "/attendance/mark",
            data={
                "course_id": cid,
                "attendance_date": day,
                f"status_{sid}": st,
            },
            follow_redirects=True,
        )
        assert resp.status_code == 200

    with app.app_context():
        stu = Student.query.get(sid)
        assert stu.calculate_attendance_percentage(cid) == 75.0
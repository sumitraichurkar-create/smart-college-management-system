from app.models import Student, Course, Assessment
from tests.conftest import login_as


def test_faculty_add_and_update_assessment(client, app):
    login_as(client, "faculty_t")
    with app.app_context():
        sid = Student.query.filter_by(roll_number="TEST001").first().id
        cid = Course.query.filter_by(code="CS101").first().id

    resp = client.post(
        "/assessments/manage",
        data={
            "student_id": sid,
            "course_id": cid,
            "academic_term": "2026-Spring",
            "previous_exam_marks": 70.0,
            "internal_marks": 75.0,
            "assignment_score": 80.0,
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"New assessment record added" in resp.data

    with app.app_context():
        rec = Assessment.query.filter_by(student_id=sid, course_id=cid).first()
        assert rec is not None
        assert rec.internal_marks == 75.0
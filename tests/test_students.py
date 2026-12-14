from app.models import Student, Course
from tests.conftest import login_as


def test_admin_can_add_student_and_search(client, app):
    login_as(client, "admin_t")
    resp = client.post(
        "/students/add",
        data={
            "full_name": "Neha Kapoor",
            "username": "neha_k",
            "email": "neha@test.edu",
            "roll_number": "TEST002",
            "department": "Computer Science",
            "semester": 4,
            "password": "secret123",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Student created successfully" in resp.data

    with app.app_context():
        assert Student.query.filter_by(roll_number="TEST002").first() is not None

    search_resp = client.get("/students/?search=TEST002")
    assert search_resp.status_code == 200
    assert b"Neha Kapoor" in search_resp.data


def test_admin_can_add_course(client, app):
    login_as(client, "admin_t")
    resp = client.post(
        "/students/courses/add",
        data={
            "code": "CS202",
            "name": "Algorithms",
            "department": "Computer Science",
            "semester": 4,
            "credits": 4,
            "faculty_id": 0,
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    with app.app_context():
        assert Course.query.filter_by(code="CS202").first() is not None
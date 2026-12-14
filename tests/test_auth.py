from tests.conftest import login_as


def test_login_logout_all_roles(client):
    for uname in ("admin_t", "faculty_t", "student_t"):
        resp = login_as(client, uname)
        assert resp.status_code == 200
        assert b"Welcome back" in resp.data
        out = client.get("/auth/logout", follow_redirects=True)
        assert out.status_code == 200
        assert b"signed out" in out.data


def test_role_protection(client):
    # Student cannot access admin dashboard or student management list
    login_as(client, "student_t")
    assert client.get("/dashboard/admin").status_code == 403
    assert client.get("/students/").status_code == 403
    assert client.get("/ml/thresholds").status_code == 403

    # Faculty cannot access admin thresholds
    client.get("/auth/logout")
    login_as(client, "faculty_t")
    assert client.get("/dashboard/admin").status_code == 403
    assert client.get("/dashboard/faculty").status_code == 200
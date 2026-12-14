from datetime import date, timedelta
from app import create_app
from app.extensions import db
from app.models import (
    User,
    Student,
    Course,
    Enrollment,
    Attendance,
    Assessment,
    RiskThreshold,
)


def seed_database():
    app = create_app()
    with app.app_context():
        db.create_all()

        if User.query.filter_by(username="admin").first():
            print("Database already seeded. Skipping duplicate creation.")
            return

        # 1. Admin Account
        admin = User(
            username="admin",
            email="admin@college.edu",
            full_name="Dr. Eleanor Vance (Admin)",
            role="admin",
        )
        admin.set_password("Admin@123")
        db.session.add(admin)

        # 2. Faculty Accounts
        faculty1 = User(
            username="faculty1",
            email="alan.turing@college.edu",
            full_name="Prof. Alan Turing",
            role="faculty",
        )
        faculty1.set_password("Faculty@123")

        faculty2 = User(
            username="faculty2",
            email="grace.hopper@college.edu",
            full_name="Prof. Grace Hopper",
            role="faculty",
        )
        faculty2.set_password("Faculty@123")
        db.session.add_all([faculty1, faculty2])
        db.session.flush()

        # 3. Courses
        course1 = Course(
            code="CS301",
            name="Machine Learning Foundations",
            department="Computer Science",
            semester=5,
            credits=4,
            faculty_id=faculty1.id,
            description="Supervised and unsupervised learning algorithms.",
        )
        course2 = Course(
            code="CS302",
            name="Database Management Systems",
            department="Computer Science",
            semester=5,
            credits=4,
            faculty_id=faculty2.id,
            description="Relational algebra, SQL, indexing, and transactions.",
        )
        db.session.add_all([course1, course2])
        db.session.flush()

        # 4. Sample Students
        sample_students = [
            ("student1", "aarav.sharma@college.edu", "Aarav Sharma", "CS2024001", "Computer Science", 5, 86, 84, 88, 9),
            ("student2", "priya.nair@college.edu", "Priya Nair", "CS2024002", "Computer Science", 5, 62, 64, 66, 7),
            ("student3", "rohan.verma@college.edu", "Rohan Verma", "CS2024003", "Computer Science", 5, 42, 45, 48, 5),
        ]

        today = date.today()
        for uname, email, fname, roll, dept, sem, prev_m, int_m, assign_m, present_days in sample_students:
            u = User(username=uname, email=email, full_name=fname, role="student")
            u.set_password("Student@123")
            db.session.add(u)
            db.session.flush()

            stu = Student(
                user_id=u.id,
                roll_number=roll,
                department=dept,
                semester=sem,
                phone="9876543210",
            )
            db.session.add(stu)
            db.session.flush()

            for c in (course1, course2):
                db.session.add(Enrollment(student_id=stu.id, course_id=c.id, status="active"))
                db.session.add(
                    Assessment(
                        student_id=stu.id,
                        course_id=c.id,
                        academic_term="2026-Spring",
                        previous_exam_marks=prev_m,
                        internal_marks=int_m,
                        assignment_score=assign_m,
                        updated_by=faculty1.id,
                    )
                )
                for day_offset in range(10):
                    att_date = today - timedelta(days=day_offset + 1)
                    status = "Present" if day_offset < present_days else "Absent"
                    db.session.add(
                        Attendance(
                            student_id=stu.id,
                            course_id=c.id,
                            date=att_date,
                            status=status,
                            marked_by=faculty1.id,
                        )
                    )

        # 5. Default Risk Thresholds
        db.session.add(
            RiskThreshold(
                high_risk_below=50.0,
                medium_risk_below=70.0,
                min_attendance_warning=75.0,
                updated_by=admin.id,
            )
        )

        db.session.commit()
        print("Database seeded successfully with sample users, courses, attendance, and assessments.")


if __name__ == "__main__":
    seed_database()
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def generate_student_report_pdf(student, course_rows, predictions, disclaimer_text) -> BytesIO:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("AI-Powered Smart College Management System", styles["Title"]))
    elements.append(Paragraph("Student Academic Report", styles["Heading2"]))
    elements.append(Spacer(1, 8))

    info_text = (
        f"<b>Name:</b> {student.user.full_name} &nbsp;&nbsp; "
        f"<b>Roll No:</b> {student.roll_number}<br/>"
        f"<b>Department:</b> {student.department} &nbsp;&nbsp; "
        f"<b>Semester:</b> {student.semester}<br/>"
        f"<b>Overall Attendance:</b> {student.calculate_attendance_percentage()}%"
    )
    elements.append(Paragraph(info_text, styles["Normal"]))
    elements.append(Spacer(1, 14))

    elements.append(Paragraph("Course Performance & Attendance", styles["Heading3"]))
    table_data = [["Course", "Attendance %", "Prev Exam", "Internal", "Assignment", "Final Exam"]]
    for row in course_rows:
        assess = row["assessment"]
        table_data.append(
            [
                f"{row['course'].code}",
                f"{row['attendance_pct']}%",
                str(assess.previous_exam_marks) if assess else "N/A",
                str(assess.internal_marks) if assess else "N/A",
                str(assess.assignment_score) if assess else "N/A",
                str(assess.final_exam_marks) if (assess and assess.final_exam_marks is not None) else "N/A",
            ]
        )

    t = Table(table_data, hAlign="LEFT")
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(t)
    elements.append(Spacer(1, 16))

    if predictions:
        elements.append(Paragraph("Recent AI Performance Predictions (Decision Support)", styles["Heading3"]))
        pred_data = [["Course", "Predicted Score", "Risk Level", "Model", "Date"]]
        for p in predictions:
            pred_data.append(
                [
                    p.course.code,
                    f"{p.predicted_score}",
                    p.risk_level,
                    p.model_name,
                    p.created_at.strftime("%Y-%m-%d"),
                ]
            )
        pt = Table(pred_data, hAlign="LEFT")
        pt.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(pt)
        elements.append(Spacer(1, 10))
        elements.append(Paragraph(f"<i>{disclaimer_text}</i>", styles["Normal"]))

    doc.build(elements)
    buffer.seek(0)
    return buffer


def generate_course_report_pdf(course, student_rows) -> BytesIO:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("AI-Powered Smart College Management System", styles["Title"]))
    elements.append(Paragraph(f"Course Report: {course.code} - {course.name}", styles["Heading2"]))
    elements.append(
        Paragraph(
            f"<b>Department:</b> {course.department} | <b>Semester:</b> {course.semester} | "
            f"<b>Faculty:</b> {course.faculty.full_name if course.faculty else 'Unassigned'}",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 14))

    table_data = [["Roll No", "Student Name", "Attendance %", "Prev Exam", "Internal", "Assignment"]]
    for row in student_rows:
        assess = row["assessment"]
        table_data.append(
            [
                row["student"].roll_number,
                row["student"].user.full_name,
                f"{row['attendance_pct']}%",
                str(assess.previous_exam_marks) if assess else "N/A",
                str(assess.internal_marks) if assess else "N/A",
                str(assess.assignment_score) if assess else "N/A",
            ]
        )

    t = Table(table_data, hAlign="LEFT")
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(t)
    doc.build(elements)
    buffer.seek(0)
    return buffer
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, FloatField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class AssessmentForm(FlaskForm):
    student_id = SelectField("Student", coerce=int, validators=[DataRequired()])
    course_id = SelectField("Course", coerce=int, validators=[DataRequired()])
    academic_term = StringField(
        "Academic Term", default="2026-Spring", validators=[DataRequired(), Length(min=2, max=50)]
    )
    previous_exam_marks = FloatField(
        "Previous Exam Marks (0-100)", validators=[DataRequired(), NumberRange(min=0, max=100)]
    )
    internal_marks = FloatField(
        "Internal Assessment Marks (0-100)", validators=[DataRequired(), NumberRange(min=0, max=100)]
    )
    assignment_score = FloatField(
        "Assignment Score (0-100)", validators=[DataRequired(), NumberRange(min=0, max=100)]
    )
    final_exam_marks = FloatField(
        "Actual Final Exam Marks (Optional, post-exam only)",
        validators=[Optional(), NumberRange(min=0, max=100)],
    )
    submit = SubmitField("Save Assessment Marks")
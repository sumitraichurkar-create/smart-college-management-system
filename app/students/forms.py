from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, TextAreaField, SelectField, PasswordField, DateField, SubmitField
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional


class StudentForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    roll_number = StringField("Roll Number", validators=[DataRequired(), Length(min=3, max=30)])
    department = StringField("Department", validators=[DataRequired(), Length(min=2, max=100)])
    semester = IntegerField("Semester", validators=[DataRequired(), NumberRange(min=1, max=12)])
    phone = StringField("Phone", validators=[Optional(), Length(max=20)])
    date_of_birth = DateField("Date of Birth", validators=[Optional()])
    address = StringField("Address", validators=[Optional(), Length(max=255)])
    password = PasswordField("Password (required for new student)", validators=[Optional(), Length(min=6, max=128)])
    submit = SubmitField("Save Student")


class CourseForm(FlaskForm):
    code = StringField("Course Code", validators=[DataRequired(), Length(min=2, max=20)])
    name = StringField("Course Name", validators=[DataRequired(), Length(min=2, max=150)])
    department = StringField("Department", validators=[DataRequired(), Length(min=2, max=100)])
    semester = IntegerField("Semester", validators=[DataRequired(), NumberRange(min=1, max=12)])
    credits = IntegerField("Credits", validators=[DataRequired(), NumberRange(min=1, max=10)])
    faculty_id = SelectField("Assigned Faculty", coerce=int, validators=[Optional()])
    description = TextAreaField("Description", validators=[Optional(), Length(max=1000)])
    submit = SubmitField("Save Course")


class EnrollmentForm(FlaskForm):
    student_id = SelectField("Student", coerce=int, validators=[DataRequired()])
    course_id = SelectField("Course", coerce=int, validators=[DataRequired()])
    status = SelectField(
        "Status",
        choices=[("active", "Active"), ("completed", "Completed"), ("dropped", "Dropped")],
        default="active",
    )
    submit = SubmitField("Enroll Student")
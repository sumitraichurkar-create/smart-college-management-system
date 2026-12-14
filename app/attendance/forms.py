from datetime import date
from flask_wtf import FlaskForm
from wtforms import SelectField, DateField, SubmitField
from wtforms.validators import DataRequired


class AttendanceFilterForm(FlaskForm):
    course_id = SelectField("Course", coerce=int, validators=[DataRequired()])
    attendance_date = DateField("Date", default=date.today, validators=[DataRequired()])
    submit = SubmitField("Load Enrolled Students")
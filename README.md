# AI-Powered Smart College Management System

A modular, role-based web application built with **Python Flask**, **SQLAlchemy**, **Bootstrap 5**, **Chart.js**, **ReportLab**, and **Scikit-learn** to manage student records, course enrollments, attendance, assessments, academic reports, and advisory AI performance predictions.

> **AI Decision-Support Disclaimer:** The AI prediction module is strictly an advisory decision-support tool using only pre-examination data. It does NOT automatically assign grades, determine exam eligibility, or trigger disciplinary actions. Faculty must manually review flagged students.

## Technology Stack
- **Backend:** Python Flask, Flask Blueprints, Flask-Login, Flask-WTF (CSRF), Werkzeug
- **Database & ORM:** SQLite, Flask-SQLAlchemy
- **Frontend:** HTML5, CSS3, Bootstrap 5, Jinja2, JavaScript, Chart.js
- **Machine Learning:** Scikit-learn (Linear Regression, Random Forest, Gradient Boosting), Pandas, NumPy, Joblib
- **Reports & Testing:** ReportLab (PDF), CSV, Pytest

## Project Structure
- `app.py` / `config.py`: Application entry point and configuration
- `app/models.py`: SQLAlchemy ORM schema (`User`, `Student`, `Course`, `Enrollment`, `Attendance`, `Assessment`, `Prediction`, `RiskThreshold`, `FacultyReview`)
- `app/auth`, `app/students`, `app/attendance`, `app/assessments`, `app/reports`, `app/ml`, `app/dashboard`: Modular Flask Blueprints
- `ml_engine/`: Synthetic data generator and multi-model training/selection script
- `saved_models/`: Persisted `.joblib` model and evaluation metadata
- `seed.py`: Database seeding script
- `tests/`: Automated Pytest suite

## Setup & Execution (Windows PowerShell)
1. Create and activate virtual environment:
   `python -m venv venv`
   `.\venv\Scripts\Activate.ps1`
2. Install dependencies:
   `pip install -r requirements.txt`
3. Initialize database and seed sample data:
   `flask --app app init-db`
   `python seed.py`
4. Generate synthetic ML dataset and train/select best model:
   `python -m ml_engine.generate_data`
   `python -m ml_engine.train_model`
5. Run the Flask server:
   `python app.py`
6. Run automated tests:
   `pytest -v`

## Sample Login Credentials
| Role | Username | Password |
| :--- | :--- | :--- |
| Admin | `admin` | `Admin@123` |
| Faculty | `faculty1` | `Faculty@123` |
| Faculty | `faculty2` | `Faculty@123` |
| Student | `student1` | `Student@123` |
| Student | `student2` | `Student@123` |
| Student | `student3` | `Student@123` |
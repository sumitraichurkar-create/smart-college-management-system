from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy.exc import SQLAlchemyError
from app.extensions import db
from app.models import User, Student
from app.auth import auth_bp
from app.auth.forms import LoginForm, StudentRegisterForm, ChangePasswordForm


def _redirect_by_role(role: str):
    if role == "admin":
        return redirect(url_for("dashboard.admin_dashboard"))
    if role == "faculty":
        return redirect(url_for("dashboard.faculty_dashboard"))
    return redirect(url_for("dashboard.student_dashboard"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return _redirect_by_role(current_user.role)

    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.username.data.strip()
        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier)
        ).first()

        if user and user.is_active and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            flash(f"Welcome back, {user.full_name}!", "success")
            next_page = request.args.get("next")
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            return _redirect_by_role(user.role)

        flash("Invalid credentials or inactive account.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return _redirect_by_role(current_user.role)

    form = StudentRegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data.strip()).first():
            flash("Username is already taken.", "danger")
            return render_template("auth/register.html", form=form)
        if User.query.filter_by(email=form.email.data.strip()).first():
            flash("Email is already registered.", "danger")
            return render_template("auth/register.html", form=form)
        if Student.query.filter_by(roll_number=form.roll_number.data.strip()).first():
            flash("Roll number already exists.", "danger")
            return render_template("auth/register.html", form=form)

        try:
            user = User(
                username=form.username.data.strip(),
                email=form.email.data.strip(),
                full_name=form.full_name.data.strip(),
                role="student",
            )
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.flush()

            student = Student(
                user_id=user.id,
                roll_number=form.roll_number.data.strip().upper(),
                department=form.department.data.strip(),
                semester=form.semester.data,
                phone=form.phone.data.strip() if form.phone.data else None,
            )
            db.session.add(student)
            db.session.commit()
            flash("Registration successful! You may now sign in.", "success")
            return redirect(url_for("auth.login"))
        except SQLAlchemyError:
            db.session.rollback()
            flash("An error occurred during registration. Please try again.", "danger")

    return render_template("auth/register.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Current password is incorrect.", "danger")
        else:
            try:
                current_user.set_password(form.new_password.data)
                db.session.commit()
                flash("Password updated successfully.", "success")
                return redirect(url_for("auth.profile"))
            except SQLAlchemyError:
                db.session.rollback()
                flash("Could not update password.", "danger")

    return render_template("auth/profile.html", form=form)
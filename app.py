from __future__ import annotations

import os
from datetime import datetime, date, time
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "instance", "edu_mvp.db")

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "login"


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)
    login_manager.init_app(app)

    with app.app_context():
        db.create_all()
        seed_data()

    register_routes(app)
    return app


class Role(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("role.id"), nullable=False)
    is_active_user = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    role = db.relationship("Role")

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    @property
    def is_active(self):
        return self.is_active_user


class Group(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30), unique=True, nullable=False)
    course = db.Column(db.Integer, nullable=False)


class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    credits = db.Column(db.Integer, default=4)


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey("group.id"), nullable=False)
    enrollment_year = db.Column(db.Integer, nullable=False)
    education_form = db.Column(db.String(30), default="kunduzgi")
    education_language = db.Column(db.String(20), default="o'zbek")

    user = db.relationship("User")
    group = db.relationship("Group")


class Teacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
    position = db.Column(db.String(100), default="O'qituvchi")

    user = db.relationship("User")


class Grade(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teacher.id"), nullable=False)
    grade = db.Column(db.Integer, nullable=False)
    grade_type = db.Column(db.String(30), default="yakuniy")
    grade_date = db.Column(db.Date, default=date.today)

    student = db.relationship("Student")
    subject = db.relationship("Subject")
    teacher = db.relationship("Teacher")


class Schedule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("group.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teacher.id"), nullable=False)
    room = db.Column(db.String(20), nullable=False)
    day_of_week = db.Column(db.String(20), nullable=False)
    lesson_time = db.Column(db.String(20), nullable=False)

    group = db.relationship("Group")
    subject = db.relationship("Subject")
    teacher = db.relationship("Teacher")


class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    schedule_id = db.Column(db.Integer, db.ForeignKey("schedule.id"), nullable=False)
    attend_date = db.Column(db.Date, default=date.today)
    status = db.Column(db.String(20), default="keldi")

    student = db.relationship("Student")
    schedule = db.relationship("Schedule")


@login_manager.user_loader
def load_user(user_id: str):
    return User.query.get(int(user_id))


def role_required(*roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return login_manager.unauthorized()
            if current_user.role.name not in roles:
                flash("Bu bo'limga kirish huquqi yo'q.", "danger")
                return redirect(url_for("dashboard"))
            return func(*args, **kwargs)

        return wrapper

    return decorator


def register_routes(app: Flask) -> None:
    @app.route("/")
    def home():
        stats = {
            "students": Student.query.count(),
            "teachers": Teacher.query.count(),
            "subjects": Subject.query.count(),
            "groups": Group.query.count(),
        }
        return render_template("home.html", stats=stats)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user = User.query.filter_by(username=username).first()
            if user and user.check_password(password):
                login_user(user)
                flash("Tizimga muvaffaqiyatli kirdingiz.", "success")
                return redirect(url_for("dashboard"))
            flash("Login yoki parol xato.", "danger")
        return render_template("login.html")

    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        flash("Tizimdan chiqdingiz.", "info")
        return redirect(url_for("home"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        role = current_user.role.name
        if role == "student":
            student = Student.query.filter_by(user_id=current_user.id).first()
            grades = Grade.query.filter_by(student_id=student.id).all()
            attendance = Attendance.query.filter_by(student_id=student.id).all()
            schedule = Schedule.query.filter_by(group_id=student.group_id).all()
            avg_grade = round(sum(g.grade for g in grades) / len(grades), 2) if grades else 0
            return render_template(
                "student_dashboard.html",
                student=student,
                grades=grades,
                attendance=attendance,
                schedule=schedule,
                avg_grade=avg_grade,
            )

        if role == "teacher":
            teacher = Teacher.query.filter_by(user_id=current_user.id).first()
            schedules = Schedule.query.filter_by(teacher_id=teacher.id).all()
            grades = Grade.query.filter_by(teacher_id=teacher.id).all()
            return render_template("teacher_dashboard.html", teacher=teacher, schedules=schedules, grades=grades)

        return render_template(
            "admin_dashboard.html",
            users=User.query.order_by(User.id.desc()).all(),
            students=Student.query.all(),
            teachers=Teacher.query.all(),
            groups=Group.query.all(),
            subjects=Subject.query.all(),
        )

    @app.route("/grades/add", methods=["GET", "POST"])
    @login_required
    @role_required("teacher", "admin")
    def add_grade():
        students = Student.query.all()
        subjects = Subject.query.all()
        teachers = Teacher.query.all()
        teacher = Teacher.query.filter_by(user_id=current_user.id).first() if current_user.role.name == "teacher" else None
        if request.method == "POST":
            teacher_id = teacher.id if teacher else int(request.form["teacher_id"])
            grade = Grade(
                student_id=int(request.form["student_id"]),
                subject_id=int(request.form["subject_id"]),
                teacher_id=teacher_id,
                grade=int(request.form["grade"]),
                grade_type=request.form["grade_type"],
                grade_date=datetime.strptime(request.form["grade_date"], "%Y-%m-%d").date(),
            )
            db.session.add(grade)
            db.session.commit()
            flash("Baho muvaffaqiyatli qo'shildi.", "success")
            return redirect(url_for("dashboard"))
        return render_template("add_grade.html", students=students, subjects=subjects, teachers=teachers, teacher=teacher)

    @app.route("/attendance/add", methods=["GET", "POST"])
    @login_required
    @role_required("teacher", "admin")
    def add_attendance():
        students = Student.query.all()
        schedules = Schedule.query.all()
        if request.method == "POST":
            attendance = Attendance(
                student_id=int(request.form["student_id"]),
                schedule_id=int(request.form["schedule_id"]),
                attend_date=datetime.strptime(request.form["attend_date"], "%Y-%m-%d").date(),
                status=request.form["status"],
            )
            db.session.add(attendance)
            db.session.commit()
            flash("Davomat saqlandi.", "success")
            return redirect(url_for("dashboard"))
        return render_template("add_attendance.html", students=students, schedules=schedules)

    @app.route("/students/add", methods=["GET", "POST"])
    @login_required
    @role_required("admin")
    def add_student():
        groups = Group.query.all()
        if request.method == "POST":
            user = User(
                username=request.form["username"],
                full_name=request.form["full_name"],
                email=request.form["email"],
                role_id=Role.query.filter_by(name="student").first().id,
            )
            user.set_password(request.form["password"])
            db.session.add(user)
            db.session.flush()

            student = Student(
                user_id=user.id,
                group_id=int(request.form["group_id"]),
                enrollment_year=int(request.form["enrollment_year"]),
                education_form=request.form["education_form"],
                education_language=request.form["education_language"],
            )
            db.session.add(student)
            db.session.commit()
            flash("Yangi talaba qo'shildi.", "success")
            return redirect(url_for("dashboard"))
        return render_template("add_student.html", groups=groups)

    @app.route("/reports")
    @login_required
    @role_required("admin")
    def reports():
        students = Student.query.count()
        teachers = Teacher.query.count()
        grades = Grade.query.all()
        avg_grade = round(sum(g.grade for g in grades) / len(grades), 2) if grades else 0
        attendance_total = Attendance.query.count()
        missed = Attendance.query.filter_by(status="kelmadi").count()
        return render_template(
            "reports.html",
            students=students,
            teachers=teachers,
            avg_grade=avg_grade,
            attendance_total=attendance_total,
            missed=missed,
        )


def seed_data() -> None:
    if Role.query.count() == 0:
        for role_name in ["admin", "teacher", "student"]:
            db.session.add(Role(name=role_name))
        db.session.commit()

    if User.query.count() > 0:
        return

    admin_role = Role.query.filter_by(name="admin").first()
    teacher_role = Role.query.filter_by(name="teacher").first()
    student_role = Role.query.filter_by(name="student").first()

    admin = User(username="admin", full_name="Tizim Administratori", email="admin@example.com", role_id=admin_role.id)
    admin.set_password("admin123")
    teacher_user = User(username="teacher1", full_name="Xolmonov S.", email="teacher@example.com", role_id=teacher_role.id)
    teacher_user.set_password("teacher123")
    student_user = User(username="student1", full_name="Soliyev Nurbek", email="student@example.com", role_id=student_role.id)
    student_user.set_password("student123")

    db.session.add_all([admin, teacher_user, student_user])
    db.session.flush()

    group = Group(name="DI-403", course=4)
    db.session.add(group)
    db.session.flush()

    teacher = Teacher(user_id=teacher_user.id, position="Dotsent")
    student = Student(user_id=student_user.id, group_id=group.id, enrollment_year=2022, education_form="kunduzgi", education_language="o'zbek")
    db.session.add_all([teacher, student])
    db.session.flush()

    subjects = [
        Subject(name="Axborot tizimlari", code="AT-101", semester=8, credits=5),
        Subject(name="Ma'lumotlar bazasi", code="MB-201", semester=7, credits=5),
        Subject(name="Dasturiy injiniring", code="DI-301", semester=8, credits=6),
    ]
    db.session.add_all(subjects)
    db.session.flush()

    schedules = [
        Schedule(group_id=group.id, subject_id=subjects[0].id, teacher_id=teacher.id, room="A-101", day_of_week="Dushanba", lesson_time="09:00"),
        Schedule(group_id=group.id, subject_id=subjects[1].id, teacher_id=teacher.id, room="A-205", day_of_week="Chorshanba", lesson_time="11:00"),
        Schedule(group_id=group.id, subject_id=subjects[2].id, teacher_id=teacher.id, room="B-301", day_of_week="Juma", lesson_time="14:00"),
    ]
    db.session.add_all(schedules)
    db.session.flush()

    db.session.add_all([
        Grade(student_id=student.id, subject_id=subjects[0].id, teacher_id=teacher.id, grade=5, grade_type="oraliq"),
        Grade(student_id=student.id, subject_id=subjects[1].id, teacher_id=teacher.id, grade=4, grade_type="yakuniy"),
        Attendance(student_id=student.id, schedule_id=schedules[0].id, status="keldi"),
        Attendance(student_id=student.id, schedule_id=schedules[1].id, status="kelmadi"),
    ])
    db.session.commit()


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)

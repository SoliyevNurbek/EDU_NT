from __future__ import annotations

import os
from collections import defaultdict
from datetime import datetime, date
from functools import wraps
from uuid import uuid4

from flask import Flask, abort, flash, redirect, render_template, request, send_from_directory, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from sqlalchemy import text
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "instance", "edu_mvp.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "login"


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["UPLOAD_FOLDER"] = UPLOAD_DIR

    db.init_app(app)
    login_manager.init_app(app)

    with app.app_context():
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
        db.create_all()
        migrate_schema()
        seed_data()

    @app.template_filter("percent_score")
    def percent_score(value):
        if value is None:
            return 0
        return value * 20 if value <= 5 else value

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


class IndependentTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    deadline = db.Column(db.Date, nullable=False)
    max_score = db.Column(db.Integer, default=100)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teacher.id"), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey("group.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    subject = db.relationship("Subject")
    teacher = db.relationship("Teacher")
    group = db.relationship("Group")


class TaskSubmission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey("independent_task.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    note = db.Column(db.Text, nullable=True)
    file_name = db.Column(db.String(255), nullable=True)
    file_path = db.Column(db.String(255), nullable=True)
    score = db.Column(db.Integer, nullable=True)
    feedback = db.Column(db.Text, nullable=True)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    task = db.relationship("IndependentTask")
    student = db.relationship("Student")


class StudyMaterial(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    topic = db.Column(db.String(120), default="Umumiy")
    description = db.Column(db.Text, nullable=True)
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teacher.id"), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    subject = db.relationship("Subject")
    teacher = db.relationship("Teacher")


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


def save_uploaded_file(file_storage, category: str) -> tuple[str, str] | tuple[None, None]:
    if not file_storage or not file_storage.filename:
        return None, None

    original_name = secure_filename(file_storage.filename)
    if not original_name:
        return None, None

    category_dir = os.path.join(UPLOAD_DIR, category)
    os.makedirs(category_dir, exist_ok=True)

    unique_name = f"{uuid4().hex}_{original_name}"
    absolute_path = os.path.join(category_dir, unique_name)
    file_storage.save(absolute_path)

    relative_path = os.path.join(category, unique_name).replace("\\", "/")
    return original_name, relative_path


def migrate_schema() -> None:
    material_columns = {
        row[1] for row in db.session.execute(text("PRAGMA table_info(study_material)")).fetchall()
    }
    if "topic" not in material_columns:
        db.session.execute(text("ALTER TABLE study_material ADD COLUMN topic VARCHAR(120) DEFAULT 'Umumiy'"))
        db.session.commit()


def register_routes(app: Flask) -> None:
    def get_student_data():
        student = Student.query.filter_by(user_id=current_user.id).first()
        grades = Grade.query.filter_by(student_id=student.id).order_by(Grade.grade_date.desc()).all()
        attendance = Attendance.query.filter_by(student_id=student.id).order_by(Attendance.attend_date.desc()).all()
        schedule = Schedule.query.filter_by(group_id=student.group_id).order_by(Schedule.day_of_week.asc(), Schedule.lesson_time.asc()).all()
        tasks = IndependentTask.query.filter_by(group_id=student.group_id).order_by(IndependentTask.deadline.asc()).all()
        submissions = TaskSubmission.query.filter_by(student_id=student.id).all()
        subject_ids = sorted({item.subject_id for item in schedule})
        materials = (
            StudyMaterial.query.filter(StudyMaterial.subject_id.in_(subject_ids))
            .order_by(StudyMaterial.uploaded_at.desc())
            .all()
            if subject_ids
            else []
        )
        submission_map = {submission.task_id: submission for submission in submissions}
        avg_grade = round(sum(g.grade for g in grades) / len(grades), 2) if grades else 0

        attendance_stats = defaultdict(lambda: {"subject_name": "", "total": 0, "missed": 0, "percentage": 0})
        for record in attendance:
            subject_id = record.schedule.subject_id
            stat = attendance_stats[subject_id]
            stat["subject_name"] = record.schedule.subject.name
            stat["total"] += 1
            if record.status == "kelmadi":
                stat["missed"] += 1

        mb_rows = []
        for subject_id, stat in attendance_stats.items():
            percentage = round((stat["missed"] / stat["total"]) * 100, 2) if stat["total"] else 0
            stat["percentage"] = percentage
            stat["is_risk"] = percentage > 25
            mb_rows.append(stat)

        mb_rows.sort(key=lambda item: item["percentage"], reverse=True)

        return {
            "student": student,
            "grades": grades,
            "attendance": attendance,
            "schedule": schedule,
            "tasks": tasks,
            "materials": materials,
            "submission_map": submission_map,
            "avg_grade": avg_grade,
            "today": date.today(),
            "mb_rows": mb_rows,
            "overdue_tasks": sum(1 for task in tasks if task.deadline < date.today() and task.id not in submission_map),
        }

    def get_teacher_data():
        teacher = Teacher.query.filter_by(user_id=current_user.id).first()
        schedules = Schedule.query.filter_by(teacher_id=teacher.id).order_by(Schedule.day_of_week.asc(), Schedule.lesson_time.asc()).all()
        grades = Grade.query.filter_by(teacher_id=teacher.id).order_by(Grade.grade_date.desc()).all()
        tasks = IndependentTask.query.filter_by(teacher_id=teacher.id).order_by(IndependentTask.deadline.asc()).all()
        materials = StudyMaterial.query.filter_by(teacher_id=teacher.id).order_by(StudyMaterial.uploaded_at.desc()).all()
        submissions = (
            TaskSubmission.query.join(IndependentTask, TaskSubmission.task_id == IndependentTask.id)
            .filter(IndependentTask.teacher_id == teacher.id)
            .order_by(TaskSubmission.submitted_at.desc())
            .all()
        )
        return {
            "teacher": teacher,
            "schedules": schedules,
            "grades": grades,
            "tasks": tasks,
            "materials": materials,
            "submissions": submissions,
            "pending_submissions": sum(1 for submission in submissions if submission.score is None),
        }

    def get_admin_data():
        return {
            "users": User.query.order_by(User.id.desc()).all(),
            "students": Student.query.all(),
            "teachers": Teacher.query.all(),
            "groups": Group.query.all(),
            "subjects": Subject.query.all(),
            "schedules": Schedule.query.order_by(Schedule.day_of_week.asc(), Schedule.lesson_time.asc()).all(),
        }

    def get_profile_context():
        role = current_user.role.name
        profile_meta = []
        if role == "student":
            student = Student.query.filter_by(user_id=current_user.id).first()
            profile_meta = [
                ("Rol", "Talaba"),
                ("Guruh", student.group.name),
                ("Qabul yili", student.enrollment_year),
                ("Ta'lim shakli", student.education_form),
                ("Ta'lim tili", student.education_language),
            ]
        elif role == "teacher":
            teacher = Teacher.query.filter_by(user_id=current_user.id).first()
            profile_meta = [
                ("Rol", "O'qituvchi"),
                ("Lavozim", teacher.position),
                ("Login", current_user.username),
                ("Email", current_user.email),
            ]
        else:
            profile_meta = [
                ("Rol", "Administrator"),
                ("Login", current_user.username),
                ("Email", current_user.email),
                ("Vakolat", "Tizim nazorati va boshqaruvi"),
            ]
        return {"profile_meta": profile_meta}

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

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))

        groups = Group.query.order_by(Group.name.asc()).all()

        if request.method == "POST":
            full_name = request.form.get("full_name", "").strip()
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")
            group_id = request.form.get("group_id", type=int)
            enrollment_year = request.form.get("enrollment_year", type=int)
            education_form = request.form.get("education_form", "kunduzgi").strip()
            education_language = request.form.get("education_language", "o'zbek").strip()

            if not all([full_name, username, email, password, confirm_password, group_id, enrollment_year]):
                flash("Barcha maydonlarni to'ldiring.", "danger")
            elif password != confirm_password:
                flash("Parollar mos emas.", "danger")
            elif User.query.filter_by(username=username).first():
                flash("Bu login allaqachon mavjud.", "danger")
            elif User.query.filter_by(email=email).first():
                flash("Bu email allaqachon ro'yxatdan o'tgan.", "danger")
            else:
                student_role = Role.query.filter_by(name="student").first()
                user = User(
                    username=username,
                    full_name=full_name,
                    email=email,
                    role_id=student_role.id,
                )
                user.set_password(password)
                db.session.add(user)
                db.session.flush()

                student = Student(
                    user_id=user.id,
                    group_id=group_id,
                    enrollment_year=enrollment_year,
                    education_form=education_form,
                    education_language=education_language,
                )
                db.session.add(student)
                db.session.commit()

                flash("Ro'yxatdan o'tish muvaffaqiyatli yakunlandi. Endi tizimga kirishingiz mumkin.", "success")
                return redirect(url_for("login"))

        return render_template("register.html", groups=groups, current_year=datetime.now().year)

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
            return render_template("student_dashboard.html", **get_student_data())

        if role == "teacher":
            return render_template("teacher_dashboard.html", **get_teacher_data())

        return render_template("admin_dashboard.html", **get_admin_data())

    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        if request.method == "POST":
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            if not full_name or not email:
                flash("F.I.Sh va email majburiy.", "danger")
            elif User.query.filter(User.email == email, User.id != current_user.id).first():
                flash("Bu email boshqa foydalanuvchiga tegishli.", "danger")
            elif password and password != confirm_password:
                flash("Parollar mos emas.", "danger")
            else:
                current_user.full_name = full_name
                current_user.email = email
                if password:
                    current_user.set_password(password)
                db.session.commit()
                flash("Profil ma'lumotlari yangilandi.", "success")
                return redirect(url_for("profile"))

        return render_template("profile.html", profile_user=current_user, **get_profile_context())

    @app.route("/admin/users")
    @login_required
    @role_required("admin")
    def admin_users():
        return render_template("admin_users.html", **get_admin_data())

    @app.route("/admin/schedules")
    @login_required
    @role_required("admin")
    def admin_schedules():
        return render_template("admin_schedules.html", **get_admin_data())

    @app.route("/teacher/schedule")
    @login_required
    @role_required("teacher")
    def teacher_schedule():
        return render_template("teacher_schedule.html", **get_teacher_data())

    @app.route("/teacher/tasks")
    @login_required
    @role_required("teacher")
    def teacher_tasks():
        return render_template("teacher_tasks.html", **get_teacher_data())

    @app.route("/teacher/submissions")
    @login_required
    @role_required("teacher")
    def teacher_submissions():
        return render_template("teacher_submissions.html", **get_teacher_data())

    @app.route("/teacher/materials")
    @login_required
    @role_required("teacher")
    def teacher_materials():
        return render_template("teacher_materials.html", **get_teacher_data())

    @app.route("/student/grades")
    @login_required
    @role_required("student")
    def student_grades():
        return render_template("student_grades.html", **get_student_data())

    @app.route("/student/tasks")
    @login_required
    @role_required("student")
    def student_tasks():
        return render_template("student_tasks.html", **get_student_data())

    @app.route("/student/materials")
    @login_required
    @role_required("student")
    def student_materials():
        return render_template("student_materials.html", **get_student_data())

    @app.route("/student/attendance")
    @login_required
    @role_required("student")
    def student_attendance():
        return render_template("student_attendance.html", **get_student_data())

    @app.route("/student/mb")
    @login_required
    @role_required("student")
    def student_mb():
        return render_template("student_mb.html", **get_student_data())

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

    @app.route("/schedule/add", methods=["GET", "POST"])
    @login_required
    @role_required("admin")
    def add_schedule():
        groups = Group.query.order_by(Group.name.asc()).all()
        subjects = Subject.query.order_by(Subject.name.asc()).all()
        teachers = Teacher.query.all()
        if request.method == "POST":
            schedule = Schedule(
                group_id=int(request.form["group_id"]),
                subject_id=int(request.form["subject_id"]),
                teacher_id=int(request.form["teacher_id"]),
                room=request.form["room"].strip(),
                day_of_week=request.form["day_of_week"].strip(),
                lesson_time=request.form["lesson_time"].strip(),
            )
            db.session.add(schedule)
            db.session.commit()
            flash("Dars jadvali muvaffaqiyatli qo'shildi.", "success")
            return redirect(url_for("dashboard"))
        return render_template("add_schedule.html", groups=groups, subjects=subjects, teachers=teachers)

    @app.route("/tasks/add", methods=["GET", "POST"])
    @login_required
    @role_required("teacher")
    def add_task():
        teacher = Teacher.query.filter_by(user_id=current_user.id).first()
        schedules = Schedule.query.filter_by(teacher_id=teacher.id).all()
        group_ids = sorted({item.group_id for item in schedules})
        subject_ids = sorted({item.subject_id for item in schedules})
        groups = Group.query.filter(Group.id.in_(group_ids)).all() if group_ids else []
        subjects = Subject.query.filter(Subject.id.in_(subject_ids)).all() if subject_ids else []

        if request.method == "POST":
            task = IndependentTask(
                title=request.form["title"].strip(),
                description=request.form.get("description", "").strip(),
                deadline=datetime.strptime(request.form["deadline"], "%Y-%m-%d").date(),
                max_score=int(request.form["max_score"]),
                subject_id=int(request.form["subject_id"]),
                teacher_id=teacher.id,
                group_id=int(request.form["group_id"]),
            )
            db.session.add(task)
            db.session.commit()
            flash("Mustaqil ish topshirig'i yaratildi.", "success")
            return redirect(url_for("dashboard"))

        return render_template("add_task.html", groups=groups, subjects=subjects)

    @app.route("/materials/add", methods=["GET", "POST"])
    @login_required
    @role_required("teacher")
    def add_material():
        teacher = Teacher.query.filter_by(user_id=current_user.id).first()
        schedules = Schedule.query.filter_by(teacher_id=teacher.id).all()
        subject_ids = sorted({item.subject_id for item in schedules})
        subjects = Subject.query.filter(Subject.id.in_(subject_ids)).all() if subject_ids else []

        if request.method == "POST":
            uploaded_file = request.files.get("material_file")
            topic = request.form.get("topic", "Umumiy").strip() or "Umumiy"
            topic_folder = secure_filename(topic) or "umumiy"
            file_name, file_path = save_uploaded_file(uploaded_file, f"materials/{topic_folder}")
            if not file_path:
                flash("Material faylini yuklang.", "danger")
            else:
                material = StudyMaterial(
                    title=request.form["title"].strip(),
                    topic=topic,
                    description=request.form.get("description", "").strip(),
                    file_name=file_name,
                    file_path=file_path,
                    subject_id=int(request.form["subject_id"]),
                    teacher_id=teacher.id,
                )
                db.session.add(material)
                db.session.commit()
                flash("Dars materiali yuklandi.", "success")
                return redirect(url_for("dashboard"))

        return render_template("add_material.html", subjects=subjects)

    @app.route("/tasks/<int:task_id>/submit", methods=["GET", "POST"])
    @login_required
    @role_required("student")
    def submit_task(task_id: int):
        student = Student.query.filter_by(user_id=current_user.id).first()
        task = IndependentTask.query.get_or_404(task_id)
        if task.group_id != student.group_id:
            abort(403)

        submission = TaskSubmission.query.filter_by(task_id=task.id, student_id=student.id).first()
        if request.method == "POST":
            uploaded_file = request.files.get("submission_file")
            file_name, file_path = save_uploaded_file(uploaded_file, "submissions")

            if submission is None:
                submission = TaskSubmission(task_id=task.id, student_id=student.id)
                db.session.add(submission)

            if file_path:
                submission.file_name = file_name
                submission.file_path = file_path
            submission.note = request.form.get("note", "").strip()
            submission.submitted_at = datetime.utcnow()

            db.session.commit()
            flash("Mustaqil ish yuborildi.", "success")
            return redirect(url_for("dashboard"))

        return render_template("submit_task.html", task=task, submission=submission)

    @app.route("/submissions/<int:submission_id>/grade", methods=["GET", "POST"])
    @login_required
    @role_required("teacher")
    def grade_submission(submission_id: int):
        teacher = Teacher.query.filter_by(user_id=current_user.id).first()
        submission = TaskSubmission.query.get_or_404(submission_id)
        if submission.task.teacher_id != teacher.id:
            abort(403)

        if request.method == "POST":
            submission.score = int(request.form["score"])
            submission.feedback = request.form.get("feedback", "").strip()
            db.session.commit()
            flash("Mustaqil ish baholandi.", "success")
            return redirect(url_for("dashboard"))

        return render_template("grade_submission.html", submission=submission)

    @app.route("/uploads/<path:filename>")
    @login_required
    def uploaded_file(filename: str):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename, as_attachment=True)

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

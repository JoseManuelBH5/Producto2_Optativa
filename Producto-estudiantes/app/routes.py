from functools import wraps
from flask import (
    Blueprint,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy.exc import IntegrityError
from .models import Student, User, db

main_bp = Blueprint("main", __name__)


@main_bp.before_app_request
def load_current_user():
    user_id = session.get("user_id")
    g.user = db.session.get(User, user_id) if user_id else None


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Inicia sesión para continuar.", "error")
            return redirect(url_for("main.login"))
        return view_func(*args, **kwargs)

    return wrapped


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Inicia sesión para continuar.", "error")
            return redirect(url_for("main.login"))
        if g.user.role != "admin":
            flash("Acceso denegado: se requiere rol admin.", "error")
            return redirect(url_for("main.index"))
        return view_func(*args, **kwargs)

    return wrapped


@main_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "user").strip().lower()

        if role not in ("admin", "user"):
            role = "user"

        if not email or len(password) < 6:
            flash("Ingresa un correo válido y una contraseña de al menos 6 caracteres.", "error")
            return render_template("register.html")

        user = User(email=email, role=role)
        user.set_password(password)

        try:
            db.session.add(user)
            db.session.commit()
            flash("Cuenta creada. Ahora puedes iniciar sesión.", "success")
            return redirect(url_for("main.login"))
        except IntegrityError:
            db.session.rollback()
            flash("Ese correo ya está registrado.", "error")

    return render_template("register.html")


@main_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            session.clear()
            session["user_id"] = user.id
            flash(f"Sesión iniciada como {user.role}.", "success")
            return redirect(url_for("main.index"))

        flash("Correo o contraseña incorrectos.", "error")

    return render_template("login.html")


@main_bp.post("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada.", "success")
    return redirect(url_for("main.login"))


@main_bp.get("/")
@login_required
def index():
    search = request.args.get("q", "").strip()
    query = Student.query
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            db.or_(
                Student.full_name.ilike(pattern),
                Student.enrollment_code.ilike(pattern),
                Student.career.ilike(pattern),
            )
        )
    students = query.order_by(Student.id.desc()).all()
    return render_template("index.html", students=students, search=search)


@main_bp.route("/students/new", methods=["GET", "POST"])
@admin_required
def create_student():
    if request.method == "POST":
        enrollment_code = request.form.get("enrollment_code", "").strip()
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        career = request.form.get("career", "").strip()
        semester = int(request.form.get("semester", 1) or 1)

        if not all([enrollment_code, full_name, email, career]):
            flash("Todos los campos obligatorios deben completarse.", "error")
            return render_template("form.html", student=None)

        student = Student(
            enrollment_code=enrollment_code,
            full_name=full_name,
            email=email,
            career=career,
            semester=semester,
        )
        try:
            db.session.add(student)
            db.session.commit()
            flash("Estudiante registrado correctamente.", "success")
            return redirect(url_for("main.index"))
        except IntegrityError:
            db.session.rollback()
            flash("Ya existe un estudiante con esa matrícula o correo.", "error")

    return render_template("form.html", student=None)


@main_bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_student(student_id):
    student = Student.query.get_or_404(student_id)

    if request.method == "POST":
        student.enrollment_code = request.form.get("enrollment_code", "").strip()
        student.full_name = request.form.get("full_name", "").strip()
        student.email = request.form.get("email", "").strip()
        student.career = request.form.get("career", "").strip()
        student.semester = int(request.form.get("semester", 1) or 1)

        try:
            db.session.commit()
            flash("Datos del estudiante actualizados.", "success")
            return redirect(url_for("main.index"))
        except IntegrityError:
            db.session.rollback()
            flash("La matrícula o el correo ya pertenecen a otro estudiante.", "error")

    return render_template("form.html", student=student)


@main_bp.post("/students/<int:student_id>/delete")
@admin_required
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    db.session.delete(student)
    db.session.commit()
    flash("Estudiante eliminado.", "success")
    return redirect(url_for("main.index"))


@main_bp.get("/api/students")
@login_required
def api_students():
    students = Student.query.order_by(Student.id.asc()).all()
    return jsonify([s.to_dict() for s in students])
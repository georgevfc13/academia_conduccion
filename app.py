from datetime import date
from functools import wraps
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from mysql.connector import Error as MySQLError

from config import Config
from models.db import check_nodes_health
from models import academico


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Por favor inicia sesión para acceder al sistema.", "warning")
                return redirect(url_for("login"))
            return view(*args, **kwargs)

        return wrapped

    @app.context_processor
    def inject_globals():
        return {
            "today_iso": date.today().isoformat(),
            "distributed_mode": Config.DISTRIBUTED_MODE,
        }

    # -----------------------------------------------------------------------
    # Login y Logout
    # -----------------------------------------------------------------------

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if "user_id" in session:
            return redirect(url_for("index"))

        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            if not username or not password:
                flash("Ingresa usuario y contraseña.", "danger")
                return render_template("login.html")

            try:
                user, node_key, failover = academico.authenticate_user(username, password)
                if user:
                    session["user_id"] = user["id"]
                    session["username"] = user["username"]
                    session["rol"] = user["rol"]
                    msg = f"Bienvenido, {user['username']}."
                    if failover:
                        msg += f" (Conectado por tolerancia a fallos mediante {node_key})"
                    flash(msg, "success")
                    return redirect(url_for("index"))
                flash("Usuario o contraseña incorrectos.", "danger")
            except MySQLError as exc:
                flash(f"No fue posible conectar con la base de datos: {exc}", "danger")

        return render_template("login.html")

    @app.route("/logout", methods=["GET", "POST"])
    def logout():
        session.clear()
        flash("Has cerrado sesión correctamente.", "info")
        return redirect(url_for("login"))

    # -----------------------------------------------------------------------
    # Inicio (Panel de resumen)
    # -----------------------------------------------------------------------

    @app.route("/", methods=["GET"])
    @login_required
    def index():
        summary = {
            "total_estudiantes": 0,
            "total_docentes": 0,
            "total_cursos": 0,
            "total_matriculas": 0,
            "total_horas": 0,
            "cursos_completados": 0,
            "resumen_horas": [],
            "read_node": "-",
            "failover_active": False,
        }
        try:
            summary = academico.get_dashboard_summary()
        except MySQLError as exc:
            flash(f"Advertencia de conexión con los nodos MySQL: {exc}", "danger")

        nodos = check_nodes_health()
        return render_template("index.html", summary=summary, nodos=nodos)

    @app.route("/api/nodos", methods=["GET"])
    @login_required
    def api_nodos():
        return jsonify({"nodos": check_nodes_health()})

    # -----------------------------------------------------------------------
    # Estudiantes (CRUD)
    # -----------------------------------------------------------------------

    @app.route("/estudiantes", methods=["GET"])
    @login_required
    def estudiantes_list():
        search = request.args.get("q", "").strip()
        estudiantes = []
        nodes_used = []
        failover = False
        try:
            estudiantes, nodes_used, failover = academico.list_estudiantes(search)
        except MySQLError as exc:
            flash(f"Error consultando estudiantes: {exc}", "danger")

        return render_template(
            "estudiantes.html",
            estudiantes=estudiantes,
            search=search,
            nodes_used=nodes_used,
            failover=failover,
        )

    @app.route("/estudiantes/crear", methods=["GET", "POST"])
    @login_required
    def estudiantes_crear():
        if request.method == "POST":
            documento = request.form.get("documento", "").strip()
            nombre = request.form.get("nombre", "").strip()
            telefono = request.form.get("telefono", "").strip()
            correo = request.form.get("correo", "").strip()

            if not all([documento, nombre, telefono, correo]):
                flash("Todos los campos del estudiante son obligatorios.", "danger")
                return render_template("estudiante_form.html", estudiante=request.form, modo="crear")

            try:
                _, fragmento, nodo, failover = academico.create_estudiante(documento, nombre, telefono, correo)
                msg = f"Estudiante '{nombre}' registrado en fragmento {fragmento} ({nodo})."
                if failover:
                    msg += " Aplicada tolerancia a fallos."
                flash(msg, "success")
                return redirect(url_for("estudiantes_list"))
            except MySQLError as exc:
                flash(f"No se pudo guardar el estudiante: {exc}", "danger")
                return render_template("estudiante_form.html", estudiante=request.form, modo="crear")

        return render_template("estudiante_form.html", estudiante={}, modo="crear")

    @app.route("/estudiantes/editar/<int:id>", methods=["GET", "POST"])
    @login_required
    def estudiantes_editar(id):
        if request.method == "POST":
            documento = request.form.get("documento", "").strip()
            nombre = request.form.get("nombre", "").strip()
            telefono = request.form.get("telefono", "").strip()
            correo = request.form.get("correo", "").strip()

            if not all([documento, nombre, telefono, correo]):
                flash("Todos los campos del estudiante son obligatorios.", "danger")
                form_data = dict(request.form)
                form_data["id"] = id
                return render_template("estudiante_form.html", estudiante=form_data, modo="editar")

            try:
                nodo, _ = academico.update_estudiante(id, documento, nombre, telefono, correo)
                flash(f"Estudiante actualizado correctamente en {nodo}.", "success")
                return redirect(url_for("estudiantes_list"))
            except (MySQLError, ValueError) as exc:
                flash(f"Error al actualizar estudiante: {exc}", "danger")

        try:
            est, _ = academico.find_estudiante(id)
        except MySQLError as exc:
            flash(f"Error buscando estudiante: {exc}", "danger")
            return redirect(url_for("estudiantes_list"))

        if not est:
            flash("El estudiante solicitado no existe.", "warning")
            return redirect(url_for("estudiantes_list"))

        return render_template("estudiante_form.html", estudiante=est, modo="editar")

    @app.route("/estudiantes/eliminar/<int:id>", methods=["GET", "POST"])
    @login_required
    def estudiantes_eliminar(id):
        try:
            nodo = academico.delete_estudiante(id)
            flash(f"Estudiante eliminado correctamente de {nodo}.", "success")
        except (MySQLError, ValueError) as exc:
            flash(f"No se pudo eliminar el estudiante: {exc}", "danger")
        return redirect(url_for("estudiantes_list"))

    # -----------------------------------------------------------------------
    # Docentes (CRUD)
    # -----------------------------------------------------------------------

    @app.route("/docentes", methods=["GET"])
    @login_required
    def docentes_list():
        docentes = []
        nodo = "-"
        failover = False
        try:
            docentes, nodo, failover = academico.list_docentes()
        except MySQLError as exc:
            flash(f"Error consultando docentes: {exc}", "danger")
        return render_template("docentes.html", docentes=docentes, nodo=nodo, failover=failover)

    @app.route("/docentes/crear", methods=["GET", "POST"])
    @login_required
    def docentes_crear():
        if request.method == "POST":
            documento = request.form.get("documento", "").strip()
            nombre = request.form.get("nombre", "").strip()
            especialidad = request.form.get("especialidad", "").strip()

            if not all([documento, nombre, especialidad]):
                flash("Completa todos los campos del docente.", "danger")
                return render_template("docente_form.html", docente=request.form, modo="crear")

            try:
                _, nodo, _ = academico.create_docente(documento, nombre, especialidad)
                flash(f"Docente '{nombre}' creado en {nodo}.", "success")
                return redirect(url_for("docentes_list"))
            except MySQLError as exc:
                flash(f"No se pudo registrar el docente: {exc}", "danger")
                return render_template("docente_form.html", docente=request.form, modo="crear")

        return render_template("docente_form.html", docente={}, modo="crear")

    @app.route("/docentes/editar/<int:id>", methods=["GET", "POST"])
    @login_required
    def docentes_editar(id):
        if request.method == "POST":
            documento = request.form.get("documento", "").strip()
            nombre = request.form.get("nombre", "").strip()
            especialidad = request.form.get("especialidad", "").strip()

            if not all([documento, nombre, especialidad]):
                flash("Todos los campos del docente son obligatorios.", "danger")
                form_data = dict(request.form)
                form_data["id"] = id
                return render_template("docente_form.html", docente=form_data, modo="editar")

            try:
                nodo, _ = academico.update_docente(id, documento, nombre, especialidad)
                flash(f"Docente actualizado en {nodo}.", "success")
                return redirect(url_for("docentes_list"))
            except MySQLError as exc:
                flash(f"Error al actualizar docente: {exc}", "danger")

        try:
            docente = academico.find_docente(id)
        except MySQLError as exc:
            flash(f"Error buscando docente: {exc}", "danger")
            return redirect(url_for("docentes_list"))

        if not docente:
            flash("Docente no encontrado.", "warning")
            return redirect(url_for("docentes_list"))

        return render_template("docente_form.html", docente=docente, modo="editar")

    @app.route("/docentes/eliminar/<int:id>", methods=["GET", "POST"])
    @login_required
    def docentes_eliminar(id):
        try:
            academico.delete_docente(id)
            flash("Docente eliminado correctamente.", "success")
        except MySQLError as exc:
            flash(f"No se puede eliminar el docente (verifica si tiene cursos asociados): {exc}", "danger")
        return redirect(url_for("docentes_list"))

    # -----------------------------------------------------------------------
    # Cursos y Matrículas (CRUD)
    # -----------------------------------------------------------------------

    @app.route("/cursos", methods=["GET"])
    @login_required
    def cursos_list():
        cursos = []
        matriculas = []
        estudiantes = []
        docentes = []
        nodo = "-"
        failover = False
        try:
            cursos, nodo, failover = academico.list_cursos()
            matriculas = academico.list_matriculas()
            estudiantes, _, _ = academico.list_estudiantes()
            docentes, _, _ = academico.list_docentes()
        except MySQLError as exc:
            flash(f"Error consultando cursos y matrículas: {exc}", "danger")

        return render_template(
            "cursos.html",
            cursos=cursos,
            matriculas=matriculas,
            estudiantes=estudiantes,
            docentes=docentes,
            nodo=nodo,
            failover=failover,
        )

    @app.route("/cursos/crear", methods=["GET", "POST"])
    @login_required
    def cursos_crear():
        docentes = []
        try:
            docentes, _, _ = academico.list_docentes()
        except MySQLError as exc:
            flash(f"Error cargando docentes: {exc}", "danger")

        if request.method == "POST":
            nombre = request.form.get("nombre", "").strip()
            categoria = request.form.get("categoria_licencia", "").strip()
            horas = request.form.get("horas_requeridas", "").strip()
            docente_id = request.form.get("docente_id", "").strip()

            if not all([nombre, categoria, horas, docente_id]):
                flash("Todos los campos del curso son obligatorios.", "danger")
                return render_template("curso_form.html", curso=request.form, docentes=docentes, modo="crear")

            try:
                _, nodo, _ = academico.create_curso(nombre, categoria, int(horas), int(docente_id))
                flash(f"Curso '{nombre}' registrado en {nodo}.", "success")
                return redirect(url_for("cursos_list"))
            except (MySQLError, ValueError) as exc:
                flash(f"No se pudo crear el curso: {exc}", "danger")
                return render_template("curso_form.html", curso=request.form, docentes=docentes, modo="crear")

        return render_template("curso_form.html", curso={}, docentes=docentes, modo="crear")

    @app.route("/cursos/editar/<int:id>", methods=["GET", "POST"])
    @login_required
    def cursos_editar(id):
        docentes = []
        try:
            docentes, _, _ = academico.list_docentes()
        except MySQLError as exc:
            flash(f"Error cargando docentes: {exc}", "danger")

        if request.method == "POST":
            nombre = request.form.get("nombre", "").strip()
            categoria = request.form.get("categoria_licencia", "").strip()
            horas = request.form.get("horas_requeridas", "").strip()
            docente_id = request.form.get("docente_id", "").strip()

            if not all([nombre, categoria, horas, docente_id]):
                flash("Todos los campos del curso son obligatorios.", "danger")
                form_data = dict(request.form)
                form_data["id"] = id
                return render_template("curso_form.html", curso=form_data, docentes=docentes, modo="editar")

            try:
                nodo, _ = academico.update_curso(id, nombre, categoria, int(horas), int(docente_id))
                flash(f"Curso actualizado en {nodo}.", "success")
                return redirect(url_for("cursos_list"))
            except (MySQLError, ValueError) as exc:
                flash(f"Error al actualizar el curso: {exc}", "danger")

        try:
            curso = academico.find_curso(id)
        except MySQLError as exc:
            flash(f"Error buscando curso: {exc}", "danger")
            return redirect(url_for("cursos_list"))

        if not curso:
            flash("Curso no encontrado.", "warning")
            return redirect(url_for("cursos_list"))

        return render_template("curso_form.html", curso=curso, docentes=docentes, modo="editar")

    @app.route("/cursos/eliminar/<int:id>", methods=["GET", "POST"])
    @login_required
    def cursos_eliminar(id):
        try:
            academico.delete_curso(id)
            flash("Curso eliminado correctamente.", "success")
        except MySQLError as exc:
            flash(f"No se pudo eliminar el curso (puede tener matrículas activas): {exc}", "danger")
        return redirect(url_for("cursos_list"))

    @app.route("/cursos/matricular", methods=["GET", "POST"])
    @login_required
    def cursos_matricular():
        if request.method == "POST":
            estudiante_id = request.form.get("estudiante_id", "").strip()
            curso_id = request.form.get("curso_id", "").strip()
            fecha_mat = request.form.get("fecha", "").strip()

            if not estudiante_id or not curso_id:
                flash("Selecciona estudiante y curso para matricular.", "danger")
                return redirect(url_for("cursos_list"))

            try:
                _, nodo = academico.create_matricula(int(estudiante_id), int(curso_id), fecha_mat)
                flash(f"Matrícula registrada correctamente en {nodo}.", "success")
            except (MySQLError, ValueError) as exc:
                flash(f"No se pudo crear la matrícula: {exc}", "danger")
            return redirect(url_for("cursos_list"))

        return redirect(url_for("cursos_list"))

    @app.route("/matriculas/eliminar/<int:id>", methods=["GET", "POST"])
    @login_required
    def matriculas_eliminar(id):
        try:
            academico.delete_matricula(id)
            flash("Matrícula eliminada correctamente.", "success")
        except (MySQLError, ValueError) as exc:
            flash(f"No se pudo eliminar la matrícula: {exc}", "danger")
        return redirect(url_for("cursos_list"))

    # -----------------------------------------------------------------------
    # Asistencias y Control de Horas
    # -----------------------------------------------------------------------

    @app.route("/asistencias", methods=["GET"])
    @login_required
    def asistencias_list():
        resumen = []
        registros = []
        matriculas = []
        failover = False
        try:
            resumen, failover = academico.list_resumen_horas()
            registros = academico.list_asistencias()
            matriculas = academico.list_matriculas()
        except MySQLError as exc:
            flash(f"Error consultando asistencias: {exc}", "danger")

        return render_template(
            "asistencias.html",
            resumen=resumen,
            registros=registros,
            matriculas=matriculas,
            failover=failover,
        )

    @app.route("/asistencias/registrar", methods=["GET", "POST"])
    @login_required
    def asistencias_registrar():
        if request.method == "POST":
            matricula_id = request.form.get("matricula_id", "").strip()
            fecha_asis = request.form.get("fecha", "").strip()
            horas = request.form.get("horas", "").strip()
            observacion = request.form.get("observacion", "").strip()

            if not matricula_id or not horas:
                flash("Selecciona una matrícula e indica la cantidad de horas.", "danger")
                return redirect(url_for("asistencias_list"))

            try:
                horas_val = float(horas)
                if horas_val <= 0 or horas_val > 12:
                    flash("Las horas deben estar entre 0.5 y 12 por sesión.", "danger")
                    return redirect(url_for("asistencias_list"))

                _, nodo = academico.registrar_asistencia(int(matricula_id), fecha_asis, horas_val, observacion)
                flash(f"Asistencia de {horas_val} h registrada en {nodo}.", "success")
            except (MySQLError, ValueError) as exc:
                flash(f"Error al registrar asistencia: {exc}", "danger")

            return redirect(url_for("asistencias_list"))

        return redirect(url_for("asistencias_list"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

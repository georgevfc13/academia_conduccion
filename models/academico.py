from datetime import date
from werkzeug.security import check_password_hash
from mysql.connector import Error as MySQLError
from config import Config
from models.db import (
    NODE_LABELS,
    connect_node,
    get_fragment_for_name,
    get_read_connection,
    get_write_connection,
    is_node_configured,
    query_all_shards,
)


def _fetch_all(conn, sql, params=()):
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()


def _fetch_one(conn, sql, params=()):
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchone()
    finally:
        cursor.close()


def _execute(conn, sql, params=()):
    cursor = conn.cursor()
    try:
        cursor.execute(sql, params)
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()


def _sync_to_node_b(sql, params=()):
    """Sincroniza tablas maestras (docentes/cursos) hacia Nodo B si está activo."""
    if not (Config.DISTRIBUTED_MODE and is_node_configured("nodo_b")):
        return
    try:
        conn_b = connect_node("nodo_b")
        try:
            _execute(conn_b, sql, params)
        finally:
            conn_b.close()
    except MySQLError:
        # Si Nodo B está caído temporalmente, el primario conserva el registro
        pass


# ---------------------------------------------------------------------------
# Autenticación
# ---------------------------------------------------------------------------

def authenticate_user(username: str, password: str):
    """Valida credenciales contra usuarios en el nodo disponible."""
    conn, node_key, failover = get_read_connection()
    try:
        user = _fetch_one(
            conn,
            "SELECT id, username, password_hash, rol FROM usuarios WHERE username = %s",
            (username.strip(),),
        )
        if user and check_password_hash(user["password_hash"], password):
            return user, node_key, failover
        return None, node_key, failover
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Estudiantes (CRUD + Fragmentación horizontal A-M / N-Z)
# ---------------------------------------------------------------------------

def list_estudiantes(search: str = ""):
    """Lista estudiantes consolidando fragmentos disponibles y sin duplicados."""
    shards = query_all_shards()
    seen_ids = set()
    estudiantes = []
    nodes_used = []
    failover_any = False

    like = f"%{search.strip()}%" if search.strip() else None
    for conn, node_key, failover in shards:
        nodes_used.append(NODE_LABELS.get(node_key, node_key))
        failover_any = failover_any or failover
        try:
            if like:
                rows = _fetch_all(
                    conn,
                    """
                    SELECT id, documento, nombre, telefono, correo, creado_en
                    FROM estudiantes
                    WHERE nombre LIKE %s OR documento LIKE %s OR correo LIKE %s
                    ORDER BY nombre ASC
                    """,
                    (like, like, like),
                )
            else:
                rows = _fetch_all(
                    conn,
                    "SELECT id, documento, nombre, telefono, correo, creado_en FROM estudiantes ORDER BY nombre ASC",
                )
            for row in rows:
                if row["id"] not in seen_ids:
                    seen_ids.add(row["id"])
                    row["fragmento"] = get_fragment_for_name(row["nombre"])
                    row["nodo"] = NODE_LABELS.get(node_key, node_key)
                    estudiantes.append(row)
        finally:
            conn.close()

    estudiantes.sort(key=lambda item: item["nombre"].lower())
    return estudiantes, nodes_used, failover_any


def find_estudiante(est_id: int):
    """Busca un estudiante por ID en los fragmentos disponibles."""
    for conn, node_key, _ in query_all_shards():
        try:
            row = _fetch_one(
                conn,
                "SELECT id, documento, nombre, telefono, correo FROM estudiantes WHERE id = %s",
                (est_id,),
            )
            if row:
                row["fragmento"] = get_fragment_for_name(row["nombre"])
                return row, node_key
        finally:
            conn.close()
    return None, None


def create_estudiante(documento: str, nombre: str, telefono: str, correo: str):
    """Inserta un estudiante en el fragmento horizontal correspondiente."""
    fragment = get_fragment_for_name(nombre)
    conn, node_key, failover = get_write_connection(fragment)
    try:
        new_id = _execute(
            conn,
            "INSERT INTO estudiantes (documento, nombre, telefono, correo) VALUES (%s, %s, %s, %s)",
            (documento.strip(), nombre.strip(), telefono.strip(), correo.strip()),
        )
        return new_id, fragment, NODE_LABELS.get(node_key, node_key), failover
    finally:
        conn.close()


def update_estudiante(est_id: int, documento: str, nombre: str, telefono: str, correo: str):
    """Actualiza el estudiante en su nodo propietario."""
    _, owner_key = find_estudiante(est_id)
    if not owner_key:
        raise ValueError("Estudiante no encontrado.")

    target_key = "primario" if owner_key == "replica" else owner_key
    try:
        conn = connect_node(target_key)
        node_key, failover = target_key, False
    except MySQLError:
        conn, node_key, failover = get_write_connection(get_fragment_for_name(nombre))

    try:
        _execute(
            conn,
            "UPDATE estudiantes SET documento=%s, nombre=%s, telefono=%s, correo=%s WHERE id=%s",
            (documento.strip(), nombre.strip(), telefono.strip(), correo.strip(), est_id),
        )
        return NODE_LABELS.get(node_key, node_key), failover
    finally:
        conn.close()


def delete_estudiante(est_id: int):
    """Elimina un estudiante de su nodo propietario."""
    _, owner_key = find_estudiante(est_id)
    if not owner_key:
        raise ValueError("Estudiante no encontrado.")

    target_key = "primario" if owner_key == "replica" else owner_key
    conn = connect_node(target_key)
    try:
        _execute(conn, "DELETE FROM estudiantes WHERE id = %s", (est_id,))
        return NODE_LABELS.get(target_key, target_key)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Docentes (CRUD)
# ---------------------------------------------------------------------------

def list_docentes():
    conn, node_key, failover = get_read_connection()
    try:
        rows = _fetch_all(
            conn,
            """
            SELECT d.id, d.documento, d.nombre, d.especialidad,
                   COUNT(c.id) AS total_cursos
            FROM docentes d
            LEFT JOIN cursos c ON c.docente_id = d.id
            GROUP BY d.id, d.documento, d.nombre, d.especialidad
            ORDER BY d.nombre ASC
            """,
        )
        return rows, NODE_LABELS.get(node_key, node_key), failover
    finally:
        conn.close()


def find_docente(doc_id: int):
    conn, _, _ = get_read_connection()
    try:
        return _fetch_one(conn, "SELECT id, documento, nombre, especialidad FROM docentes WHERE id = %s", (doc_id,))
    finally:
        conn.close()


def create_docente(documento: str, nombre: str, especialidad: str):
    conn, node_key, failover = get_write_connection("A-M")
    try:
        new_id = _execute(
            conn,
            "INSERT INTO docentes (documento, nombre, especialidad) VALUES (%s, %s, %s)",
            (documento.strip(), nombre.strip(), especialidad.strip()),
        )
        _sync_to_node_b(
            "INSERT INTO docentes (id, documento, nombre, especialidad) VALUES (%s, %s, %s) ON DUPLICATE KEY UPDATE nombre=VALUES(nombre), especialidad=VALUES(especialidad)",
            (new_id, documento.strip(), nombre.strip(), especialidad.strip()),
        )
        return new_id, NODE_LABELS.get(node_key, node_key), failover
    finally:
        conn.close()


def update_docente(doc_id: int, documento: str, nombre: str, especialidad: str):
    conn, node_key, failover = get_write_connection("A-M")
    try:
        _execute(
            conn,
            "UPDATE docentes SET documento=%s, nombre=%s, especialidad=%s WHERE id=%s",
            (documento.strip(), nombre.strip(), especialidad.strip(), doc_id),
        )
        _sync_to_node_b(
            "UPDATE docentes SET documento=%s, nombre=%s, especialidad=%s WHERE id=%s",
            (documento.strip(), nombre.strip(), especialidad.strip(), doc_id),
        )
        return NODE_LABELS.get(node_key, node_key), failover
    finally:
        conn.close()


def delete_docente(doc_id: int):
    conn, node_key, _ = get_write_connection("A-M")
    try:
        _execute(conn, "DELETE FROM docentes WHERE id = %s", (doc_id,))
        _sync_to_node_b("DELETE FROM docentes WHERE id = %s", (doc_id,))
        return NODE_LABELS.get(node_key, node_key)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Cursos y Matrículas (CRUD)
# ---------------------------------------------------------------------------

def list_cursos():
    conn, node_key, failover = get_read_connection()
    try:
        rows = _fetch_all(
            conn,
            """
            SELECT c.id, c.nombre, c.categoria_licencia, c.horas_requeridas,
                   c.docente_id, d.nombre AS docente_nombre
            FROM cursos c
            JOIN docentes d ON d.id = c.docente_id
            ORDER BY c.categoria_licencia ASC, c.nombre ASC
            """,
        )
        return rows, NODE_LABELS.get(node_key, node_key), failover
    finally:
        conn.close()


def find_curso(curso_id: int):
    conn, _, _ = get_read_connection()
    try:
        return _fetch_one(
            conn,
            "SELECT id, nombre, categoria_licencia, horas_requeridas, docente_id FROM cursos WHERE id = %s",
            (curso_id,),
        )
    finally:
        conn.close()


def create_curso(nombre: str, categoria_licencia: str, horas_requeridas: int, docente_id: int):
    conn, node_key, failover = get_write_connection("A-M")
    try:
        new_id = _execute(
            conn,
            "INSERT INTO cursos (nombre, categoria_licencia, horas_requeridas, docente_id) VALUES (%s, %s, %s, %s)",
            (nombre.strip(), categoria_licencia.strip().upper(), int(horas_requeridas), int(docente_id)),
        )
        _sync_to_node_b(
            "INSERT INTO cursos (id, nombre, categoria_licencia, horas_requeridas, docente_id) VALUES (%s, %s, %s, %s, %s) "
            "ON DUPLICATE KEY UPDATE nombre=VALUES(nombre), categoria_licencia=VALUES(categoria_licencia), horas_requeridas=VALUES(horas_requeridas), docente_id=VALUES(docente_id)",
            (new_id, nombre.strip(), categoria_licencia.strip().upper(), int(horas_requeridas), int(docente_id)),
        )
        return new_id, NODE_LABELS.get(node_key, node_key), failover
    finally:
        conn.close()


def update_curso(curso_id: int, nombre: str, categoria_licencia: str, horas_requeridas: int, docente_id: int):
    conn, node_key, failover = get_write_connection("A-M")
    try:
        _execute(
            conn,
            "UPDATE cursos SET nombre=%s, categoria_licencia=%s, horas_requeridas=%s, docente_id=%s WHERE id=%s",
            (nombre.strip(), categoria_licencia.strip().upper(), int(horas_requeridas), int(docente_id), curso_id),
        )
        _sync_to_node_b(
            "UPDATE cursos SET nombre=%s, categoria_licencia=%s, horas_requeridas=%s, docente_id=%s WHERE id=%s",
            (nombre.strip(), categoria_licencia.strip().upper(), int(horas_requeridas), int(docente_id), curso_id),
        )
        return NODE_LABELS.get(node_key, node_key), failover
    finally:
        conn.close()


def delete_curso(curso_id: int):
    conn, node_key, _ = get_write_connection("A-M")
    try:
        _execute(conn, "DELETE FROM cursos WHERE id = %s", (curso_id,))
        _sync_to_node_b("DELETE FROM cursos WHERE id = %s", (curso_id,))
        return NODE_LABELS.get(node_key, node_key)
    finally:
        conn.close()


def list_matriculas():
    shards = query_all_shards()
    seen_ids = set()
    matriculas = []
    for conn, node_key, _ in shards:
        try:
            rows = _fetch_all(
                conn,
                """
                SELECT m.id, m.fecha, m.estudiante_id, m.curso_id,
                       e.nombre AS estudiante_nombre, e.documento AS estudiante_documento,
                       c.nombre AS curso_nombre, c.categoria_licencia, c.horas_requeridas
                FROM matriculas m
                JOIN estudiantes e ON e.id = m.estudiante_id
                JOIN cursos c ON c.id = m.curso_id
                ORDER BY m.fecha DESC, m.id DESC
                """,
            )
            for row in rows:
                if row["id"] not in seen_ids:
                    seen_ids.add(row["id"])
                    row["nodo"] = NODE_LABELS.get(node_key, node_key)
                    matriculas.append(row)
        finally:
            conn.close()
    return matriculas


def create_matricula(estudiante_id: int, curso_id: int, fecha_str: str):
    est, owner_key = find_estudiante(int(estudiante_id))
    if not est:
        raise ValueError("El estudiante seleccionado no existe.")
    target_key = "primario" if owner_key == "replica" else owner_key
    conn = connect_node(target_key)
    try:
        new_id = _execute(
            conn,
            "INSERT INTO matriculas (estudiante_id, curso_id, fecha) VALUES (%s, %s, %s)",
            (int(estudiante_id), int(curso_id), fecha_str or date.today().isoformat()),
        )
        return new_id, NODE_LABELS.get(target_key, target_key)
    finally:
        conn.close()


def delete_matricula(matricula_id: int):
    for conn, node_key, _ in query_all_shards():
        try:
            found = _fetch_one(conn, "SELECT id FROM matriculas WHERE id = %s", (matricula_id,))
        finally:
            conn.close()
        if found:
            target_key = "primario" if node_key == "replica" else node_key
            wconn = connect_node(target_key)
            try:
                _execute(wconn, "DELETE FROM matriculas WHERE id = %s", (matricula_id,))
                return NODE_LABELS.get(target_key, target_key)
            finally:
                wconn.close()
    raise ValueError("Matrícula no encontrada.")


# ---------------------------------------------------------------------------
# Asistencias y Consulta Agregada de Horas
# ---------------------------------------------------------------------------

def list_resumen_horas():
    """
    Ejecuta la consulta agregada de horas cumplidas por estudiante y curso (Sección 4.2),
    consolidando los fragmentos disponibles.
    """
    shards = query_all_shards()
    seen_matriculas = set()
    resumen = []
    failover_any = False

    for conn, node_key, failover in shards:
        failover_any = failover_any or failover
        try:
            rows = _fetch_all(
                conn,
                """
                SELECT m.id AS matricula_id,
                       e.id AS estudiante_id,
                       e.documento,
                       e.nombre AS estudiante,
                       c.nombre AS curso,
                       c.categoria_licencia,
                       COALESCE(SUM(a.horas), 0) AS horas_cumplidas,
                       c.horas_requeridas
                FROM matriculas m
                JOIN estudiantes e ON e.id = m.estudiante_id
                JOIN cursos c ON c.id = m.curso_id
                LEFT JOIN asistencias a ON a.matricula_id = m.id
                GROUP BY m.id, e.id, e.documento, e.nombre, c.id, c.nombre, c.categoria_licencia, c.horas_requeridas
                ORDER BY e.nombre ASC
                """,
            )
            for row in rows:
                if row["matricula_id"] not in seen_matriculas:
                    seen_matriculas.add(row["matricula_id"])
                    cumplidas = float(row["horas_cumplidas"] or 0)
                    requeridas = float(row["horas_requeridas"] or 1)
                    porcentaje = min(100, round((cumplidas / requeridas) * 100))
                    row["horas_cumplidas"] = cumplidas
                    row["porcentaje"] = porcentaje
                    row["completado"] = cumplidas >= requeridas
                    row["nodo"] = NODE_LABELS.get(node_key, node_key)
                    resumen.append(row)
        finally:
            conn.close()

    resumen.sort(key=lambda r: r["estudiante"].lower())
    return resumen, failover_any


def list_asistencias(limit: int = 50):
    shards = query_all_shards()
    seen_ids = set()
    registros = []
    for conn, node_key, _ in shards:
        try:
            rows = _fetch_all(
                conn,
                """
                SELECT a.id, a.fecha, a.horas, a.observacion,
                       e.nombre AS estudiante, e.documento,
                       c.nombre AS curso, c.categoria_licencia
                FROM asistencias a
                JOIN matriculas m ON m.id = a.matricula_id
                JOIN estudiantes e ON e.id = m.estudiante_id
                JOIN cursos c ON c.id = m.curso_id
                ORDER BY a.fecha DESC, a.id DESC
                LIMIT %s
                """,
                (limit,),
            )
            for row in rows:
                if row["id"] not in seen_ids:
                    seen_ids.add(row["id"])
                    row["horas"] = float(row["horas"])
                    row["nodo"] = NODE_LABELS.get(node_key, node_key)
                    registros.append(row)
        finally:
            conn.close()

    registros.sort(key=lambda r: (str(r["fecha"]), r["id"]), reverse=True)
    return registros[:limit]


def registrar_asistencia(matricula_id: int, fecha_str: str, horas: float, observacion: str):
    """Registra horas de asistencia en el nodo donde reside la matrícula."""
    for conn, node_key, _ in query_all_shards():
        try:
            found = _fetch_one(conn, "SELECT id FROM matriculas WHERE id = %s", (int(matricula_id),))
        finally:
            conn.close()
        if found:
            target_key = "primario" if node_key == "replica" else node_key
            wconn = connect_node(target_key)
            try:
                new_id = _execute(
                    wconn,
                    "INSERT INTO asistencias (matricula_id, fecha, horas, observacion) VALUES (%s, %s, %s, %s)",
                    (int(matricula_id), fecha_str or date.today().isoformat(), float(horas), observacion.strip() or None),
                )
                return new_id, NODE_LABELS.get(target_key, target_key)
            finally:
                wconn.close()
    raise ValueError("La matrícula seleccionada no existe.")


def get_dashboard_summary():
    """Retorna métricas generales del sistema para el panel de inicio."""
    estudiantes, _, failover_est = list_estudiantes()
    docentes, node_doc, failover_doc = list_docentes()
    cursos, _, _ = list_cursos()
    matriculas = list_matriculas()
    resumen_horas, failover_hrs = list_resumen_horas()

    total_horas = sum(item["horas_cumplidas"] for item in resumen_horas)
    completados = sum(1 for item in resumen_horas if item["completado"])

    return {
        "total_estudiantes": len(estudiantes),
        "total_docentes": len(docentes),
        "total_cursos": len(cursos),
        "total_matriculas": len(matriculas),
        "total_horas": round(total_horas, 1),
        "cursos_completados": completados,
        "resumen_horas": resumen_horas[:6],
        "read_node": node_doc,
        "failover_active": failover_est or failover_doc or failover_hrs,
    }

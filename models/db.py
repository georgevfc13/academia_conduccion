import time
import unicodedata
import mysql.connector
from mysql.connector import Error as MySQLError
from config import Config


NODE_LABELS = {
    "primario": "Nodo Primario (A-M)",
    "replica": "Nodo Réplica (Lectura)",
    "nodo_b": "Nodo B (Fragmento N-Z)",
}


def get_node_specs():
    """Devuelve la configuración de los nodos MySQL registrados."""
    return {
        "primario": {
            "host": Config.DB_PRIMARY_HOST,
            "port": Config.DB_PRIMARY_PORT,
            "label": NODE_LABELS["primario"],
        },
        "replica": {
            "host": Config.DB_REPLICA_HOST,
            "port": Config.DB_REPLICA_PORT,
            "label": NODE_LABELS["replica"],
        },
        "nodo_b": {
            "host": Config.DB_NODE_B_HOST,
            "port": Config.DB_NODE_B_PORT,
            "label": NODE_LABELS["nodo_b"],
        },
    }


def is_node_configured(node_key: str) -> bool:
    """Indica si el nodo tiene un host configurado."""
    spec = get_node_specs().get(node_key)
    return bool(spec and spec["host"].strip())


def get_fragment_for_name(nombre: str) -> str:
    """Determina el fragmento horizontal ('A-M' o 'N-Z') según la inicial del nombre."""
    if not nombre:
        return "A-M"
    normalized = unicodedata.normalize("NFKD", nombre.strip())
    ascii_chars = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    first_char = ascii_chars[:1].upper()
    if "N" <= first_char <= "Z":
        return "N-Z"
    return "A-M"


def connect_node(node_key: str, timeout: int | None = None):
    """Abre una conexión directa hacia un nodo MySQL específico."""
    spec = get_node_specs().get(node_key)
    if not spec or not spec["host"].strip():
        raise MySQLError(f"El nodo '{node_key}' no está configurado.")
    return mysql.connector.connect(
        host=spec["host"],
        port=spec["port"],
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        connection_timeout=timeout or Config.DB_CONNECT_TIMEOUT,
        charset="utf8mb4",
        autocommit=False,
    )


def get_read_connection(fragment: str = "A-M"):
    """
    Obtiene una conexión de lectura aplicando reparto de carga y tolerancia a fallos.
    - Para fragmento N-Z en modo distribuido: prioriza nodo_b -> replica -> primario.
    - Para consultas generales / A-M: prioriza replica -> primario -> nodo_b.
    Retorna (conexion, node_key, failover_usado).
    """
    if Config.DISTRIBUTED_MODE and fragment == "N-Z" and is_node_configured("nodo_b"):
        candidates = ["nodo_b", "replica", "primario"]
    else:
        candidates = ["replica", "primario"]
        if Config.DISTRIBUTED_MODE and is_node_configured("nodo_b"):
            candidates.append("nodo_b")

    configured = [c for c in candidates if is_node_configured(c)]
    last_error = None
    for idx, node_key in enumerate(configured):
        try:
            conn = connect_node(node_key)
            return conn, node_key, idx > 0
        except MySQLError as exc:
            last_error = exc
    raise MySQLError(f"Ningún nodo de lectura disponible: {last_error}")


def get_write_connection(fragment: str = "A-M"):
    """
    Obtiene una conexión de escritura según el fragmento horizontal.
    - Fragmento N-Z (en modo distribuido): nodo_b -> primario.
    - Fragmento A-M / general: primario -> nodo_b (fallback si primario cae).
    Retorna (conexion, node_key, failover_usado).
    """
    if Config.DISTRIBUTED_MODE and fragment == "N-Z" and is_node_configured("nodo_b"):
        candidates = ["nodo_b", "primario"]
    else:
        candidates = ["primario"]
        if Config.DISTRIBUTED_MODE and is_node_configured("nodo_b"):
            candidates.append("nodo_b")

    configured = [c for c in candidates if is_node_configured(c)]
    last_error = None
    for idx, node_key in enumerate(configured):
        try:
            conn = connect_node(node_key)
            return conn, node_key, idx > 0
        except MySQLError as exc:
            last_error = exc
    raise MySQLError(f"Ningún nodo de escritura disponible: {last_error}")


def query_all_shards():
    """
    Devuelve conexiones activas para lectura consolidada de fragmentos.
    En modo distribuido consulta el grupo A-M (replica o primario) y el nodo B (N-Z).
    En modo local (un solo nodo) retorna una sola conexión al nodo disponible.
    """
    results = []
    # Grupo A-M / principal
    primary_group = ["replica", "primario"]
    for idx, node_key in enumerate(primary_group):
        if not is_node_configured(node_key):
            continue
        try:
            conn = connect_node(node_key)
            results.append((conn, node_key, idx > 0))
            break
        except MySQLError:
            continue

    # Grupo N-Z (si está en modo distribuido)
    if Config.DISTRIBUTED_MODE and is_node_configured("nodo_b"):
        try:
            conn_b = connect_node("nodo_b")
            results.append((conn_b, "nodo_b", False))
        except MySQLError:
            pass

    if not results:
        raise MySQLError("No hay nodos MySQL disponibles para consultar.")
    return results


def check_nodes_health():
    """Verifica el estado, latencia y conteo de estudiantes de cada nodo."""
    specs = get_node_specs()
    statuses = []
    for key, spec in specs.items():
        if not spec["host"].strip():
            statuses.append(
                {
                    "key": key,
                    "label": spec["label"],
                    "host": "No configurado",
                    "port": "-",
                    "online": False,
                    "configured": False,
                    "latency_ms": None,
                    "estudiantes": 0,
                    "error": "Modo local (nodo único)",
                }
            )
            continue

        start = time.perf_counter()
        try:
            conn = connect_node(key, timeout=2)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM estudiantes")
            count = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            elapsed = round((time.perf_counter() - start) * 1000, 1)
            statuses.append(
                {
                    "key": key,
                    "label": spec["label"],
                    "host": spec["host"],
                    "port": spec["port"],
                    "online": True,
                    "configured": True,
                    "latency_ms": elapsed,
                    "estudiantes": count,
                    "error": None,
                }
            )
        except MySQLError as exc:
            elapsed = round((time.perf_counter() - start) * 1000, 1)
            statuses.append(
                {
                    "key": key,
                    "label": spec["label"],
                    "host": spec["host"],
                    "port": spec["port"],
                    "online": False,
                    "configured": True,
                    "latency_ms": elapsed,
                    "estudiantes": 0,
                    "error": str(exc),
                }
            )
    return statuses

import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "academia-incca-2026-secret-key")

    # Modo distribuido: en Docker Compose es "true"; en XAMPP/local por defecto es "false"
    DISTRIBUTED_MODE = os.environ.get("DISTRIBUTED_MODE", "false").lower() == "true"

    DB_NAME = os.environ.get("DB_NAME", "academia_conduccion")
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")

    # Nodo Primario (Escrituras y Fragmento A-M)
    DB_PRIMARY_HOST = os.environ.get("DB_PRIMARY_HOST", "127.0.0.1")
    DB_PRIMARY_PORT = int(os.environ.get("DB_PRIMARY_PORT", "3306"))

    # Nodo Réplica (Lecturas y Tolerancia a fallos)
    DB_REPLICA_HOST = os.environ.get("DB_REPLICA_HOST", "")
    DB_REPLICA_PORT = int(os.environ.get("DB_REPLICA_PORT", "3306"))

    # Nodo B (Fragmento horizontal N-Z)
    DB_NODE_B_HOST = os.environ.get("DB_NODE_B_HOST", "")
    DB_NODE_B_PORT = int(os.environ.get("DB_NODE_B_PORT", "3306"))

    DB_CONNECT_TIMEOUT = int(os.environ.get("DB_CONNECT_TIMEOUT", "2"))

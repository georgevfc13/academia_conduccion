# Sistema Distribuido de Gestión Académica para Academias de Conducción

Proyecto integrador — **Universidad INCCA de Colombia · Ingeniería de Sistemas (2026)**  
Integrantes: Luis Eleicer Roa Diaz · Marco Antonio Casas Torres

## Arquitectura y tecnologías

- **Backend**: Python + Flask (patrón MVC: `app.py` como controlador, `models/` como modelo SQL, `templates/` como vista).
- **Frontend**: Bootstrap 5 + Bootstrap Icons + JavaScript de validación en cliente (`static/js/main.js`).
- **Base de datos**: MySQL con **replicación origen-réplica** (`mysql-primario` → `mysql-replica`) y **fragmentación horizontal** (`A-M` en `mysql-primario` y `N-Z` en `mysql-nodo-B`).
- **Contenedores**: Docker y Docker Compose.

## Estructura del proyecto

```text
academia_conduccion/
├── app.py                     # Rutas y controladores Flask
├── config.py                  # Configuración de nodos MySQL y entorno
├── requirements.txt           # Dependencias Python
├── Dockerfile                 # Imagen del servicio Flask
├── docker-compose.yml         # Clúster distribuido (app, primario, replica, nodo-B)
├── models/
│   ├── db.py                  # Conexión, fragmentación A-M/N-Z y failover
│   └── academico.py           # Consultas SQL y CRUD de módulos
├── database/
│   ├── schema.sql             # Creación de base de datos y 6 tablas
│   ├── seed.sql               # Sentencias INSERT de ejemplo
│   └── consultas_ejemplo.sql  # Consultas SQL agregadas y de verificación
├── docker/
│   ├── mysql-primario/init.sql
│   └── mysql-nodo-b/init.sql
├── templates/                 # Vistas HTML con Bootstrap 5
└── static/                    # CSS mínimo propio y validaciones JS
```

## Credenciales de prueba

| Usuario | Contraseña | Rol |
| --- | --- | --- |
| `admin` | `admin123` | Administrador |
| `docente_carlos` | `docente123` | Docente |
| `docente_laura` | `docente123` | Docente |

## Opción 1: Ejecución distribuida con Docker Compose

1. Levantar todos los contenedores:
   ```bash
   docker compose up -d --build
   ```
2. Verificar contenedores activos:
   ```bash
   docker compose ps
   ```
3. Abrir en el navegador: `http://localhost:5000`
4. Probar tolerancia a fallos deteniendo el nodo primario:
   ```bash
   docker stop mysql-primario
   ```
   El sistema redirige automáticamente las lecturas hacia `mysql-replica` sin interrumpir el servicio.

## Opción 2: Ejecución local con XAMPP (MySQL) + Python

1. Inicia **MySQL** desde el Panel de Control de XAMPP.
2. Importa en orden los scripts SQL (por phpMyAdmin o consola MySQL):
   - `database/schema.sql`
   - `database/seed.sql`
3. Instala las dependencias si aún no están instaladas:
   ```bash
   pip install -r requirements.txt
   ```
4. Ejecuta la aplicación Flask:
   ```bash
   python app.py
   ```
5. Abre en el navegador: `http://127.0.0.1:5000`

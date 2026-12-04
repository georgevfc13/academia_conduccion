-- ============================================================================
-- Inicialización del Nodo Primario (Nodo A: Fragmento A-M + Replicación)
-- ============================================================================

CREATE USER IF NOT EXISTS 'replicador'@'%' IDENTIFIED BY 'replica_password';
GRANT REPLICATION SLAVE ON *.* TO 'replicador'@'%';
FLUSH PRIVILEGES;

CREATE DATABASE IF NOT EXISTS academia_conduccion
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE academia_conduccion;

CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    rol ENUM('admin', 'docente') NOT NULL DEFAULT 'docente',
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS estudiantes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    documento VARCHAR(30) NOT NULL UNIQUE,
    nombre VARCHAR(120) NOT NULL,
    telefono VARCHAR(30) NOT NULL,
    correo VARCHAR(120) NOT NULL,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_estudiantes_nombre (nombre)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS docentes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    documento VARCHAR(30) NOT NULL UNIQUE,
    nombre VARCHAR(120) NOT NULL,
    especialidad VARCHAR(120) NOT NULL,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS cursos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL,
    categoria_licencia VARCHAR(20) NOT NULL,
    horas_requeridas INT NOT NULL,
    docente_id INT NOT NULL,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_cursos_docente FOREIGN KEY (docente_id) REFERENCES docentes(id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS matriculas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    estudiante_id INT NOT NULL,
    curso_id INT NOT NULL,
    fecha DATE NOT NULL,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_estudiante_curso (estudiante_id, curso_id),
    CONSTRAINT fk_matriculas_estudiante FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_matriculas_curso FOREIGN KEY (curso_id) REFERENCES cursos(id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS asistencias (
    id INT AUTO_INCREMENT PRIMARY KEY,
    matricula_id INT NOT NULL,
    fecha DATE NOT NULL,
    horas DECIMAL(5,2) NOT NULL,
    observacion VARCHAR(255) DEFAULT NULL,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_asistencias_matricula FOREIGN KEY (matricula_id) REFERENCES matriculas(id)
        ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB;

INSERT INTO usuarios (id, username, password_hash, rol) VALUES
(1, 'admin', 'scrypt:32768:8:1$GQUisiQuGXAKoH44$ba3e04f6b2be79a62a9937493c66a30165acc62dd791e5a354b65578a4c900e4775541dfc9ceef99b2796c039f3f653909da9ef5974fc897f53625a3b0929881', 'admin'),
(2, 'docente_carlos', 'scrypt:32768:8:1$7KZuTBqqwgIBIc5J$8ba2e781e8a517bb9810733ea4ec3a6d6ad1911b62ca2bdaf1c421515ae83635a930cbcd22b8e70df9bcfaa1be469f419865cd73c56d57b9ce4249bafa5f0f57', 'docente'),
(3, 'docente_laura', 'scrypt:32768:8:1$7KZuTBqqwgIBIc5J$8ba2e781e8a517bb9810733ea4ec3a6d6ad1911b62ca2bdaf1c421515ae83635a930cbcd22b8e70df9bcfaa1be469f419865cd73c56d57b9ce4249bafa5f0f57', 'docente');

INSERT INTO docentes (id, documento, nombre, especialidad) VALUES
(1, '79450120', 'Carlos Andrés Méndez', 'Normativa Vial y Teoría'),
(2, '52890341', 'Laura Sofía Gómez', 'Práctica Vehículo Liviano (B1 / C1)'),
(3, '80112456', 'Javier Eduardo Torres', 'Práctica Motocicleta (A2)'),
(4, '1014223890', 'Diana Marcela Ríos', 'Transporte Público y Carga (C2)');

INSERT INTO cursos (id, nombre, categoria_licencia, horas_requeridas, docente_id) VALUES
(1, 'Conducción Motocicleta Urbana', 'A2', 43, 3),
(2, 'Automóvil Particular Integral', 'B1', 50, 2),
(3, 'Servicio Público Liviano', 'C1', 60, 1),
(4, 'Vehículos Rígidos y Carga', 'C2', 70, 4);

-- Fragmento A-M
INSERT INTO estudiantes (id, documento, nombre, telefono, correo) VALUES
(1, '1018452310', 'Ana María Beltrán', '3104567890', 'ana.beltran@correo.edu.co'),
(2, '1020789123', 'Camilo José Duarte', '3157891234', 'camilo.duarte@correo.edu.co'),
(3, '1032456987', 'Daniela Fernanda López', '3006543210', 'daniela.lopez@correo.edu.co'),
(4, '1015987321', 'Felipe Andrés Moreno', '3209876543', 'felipe.moreno@correo.edu.co');

INSERT INTO matriculas (id, estudiante_id, curso_id, fecha) VALUES
(1, 1, 2, '2026-02-10'),
(2, 2, 1, '2026-02-12'),
(3, 3, 3, '2026-02-15'),
(4, 4, 2, '2026-02-18');

INSERT INTO asistencias (id, matricula_id, fecha, horas, observacion) VALUES
(1, 1, '2026-02-11', 4.00, 'Clase teórica: Código Nacional de Tránsito'),
(2, 1, '2026-02-14', 6.00, 'Práctica en pista: control de embrague y giro'),
(3, 1, '2026-02-19', 8.00, 'Conducción urbana asistida'),
(4, 2, '2026-02-13', 5.00, 'Teoría de seguridad activa en motocicleta'),
(5, 2, '2026-02-17', 6.00, 'Práctica de slalom y frenado de emergencia'),
(6, 3, '2026-02-16', 10.00, 'Módulo teórico transporte público'),
(7, 3, '2026-02-24', 12.00, 'Práctica en ruta comercial'),
(8, 4, '2026-02-20', 4.00, 'Inducción mecánica básica');

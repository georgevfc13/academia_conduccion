-- ============================================================================
-- Inicialización del Nodo B (Fragmento Horizontal: Estudiantes N-Z)
-- ============================================================================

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
) ENGINE=InnoDB AUTO_INCREMENT=1001;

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
    CONSTRAINT fk_cursos_docente_b FOREIGN KEY (docente_id) REFERENCES docentes(id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS matriculas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    estudiante_id INT NOT NULL,
    curso_id INT NOT NULL,
    fecha DATE NOT NULL,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_estudiante_curso_b (estudiante_id, curso_id),
    CONSTRAINT fk_matriculas_estudiante_b FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_matriculas_curso_b FOREIGN KEY (curso_id) REFERENCES cursos(id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB AUTO_INCREMENT=1001;

CREATE TABLE IF NOT EXISTS asistencias (
    id INT AUTO_INCREMENT PRIMARY KEY,
    matricula_id INT NOT NULL,
    fecha DATE NOT NULL,
    horas DECIMAL(5,2) NOT NULL,
    observacion VARCHAR(255) DEFAULT NULL,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_asistencias_matricula_b FOREIGN KEY (matricula_id) REFERENCES matriculas(id)
        ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=1001;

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

-- Fragmento N-Z (IDs desde 1001 para evitar colisiones entre nodos)
INSERT INTO estudiantes (id, documento, nombre, telefono, correo) VALUES
(1001, '1022334455', 'Natalia Valentina Ortiz', '3112233445', 'natalia.ortiz@correo.edu.co'),
(1002, '1019887766', 'Óscar Iván Pardo', '3129988776', 'oscar.pardo@correo.edu.co'),
(1003, '1030556677', 'Paula Andrea Quintero', '3185566778', 'paula.quintero@correo.edu.co'),
(1004, '1026112233', 'Sofía Alejandra Vargas', '3141122334', 'sofia.vargas@correo.edu.co');

INSERT INTO matriculas (id, estudiante_id, curso_id, fecha) VALUES
(1001, 1001, 1, '2026-02-20'),
(1002, 1002, 4, '2026-02-22'),
(1003, 1003, 2, '2026-03-01'),
(1004, 1004, 3, '2026-03-03');

INSERT INTO asistencias (id, matricula_id, fecha, horas, observacion) VALUES
(1001, 1001, '2026-02-21', 8.00, 'Equilibrio y maniobras básicas A2'),
(1002, 1001, '2026-02-28', 10.00, 'Recorrido práctico en vía secundaria'),
(1003, 1002, '2026-02-25', 14.00, 'Normativa de carga y pesos máximos'),
(1004, 1003, '2026-03-02', 6.00, 'Señalización vial y primeros auxilios'),
(1005, 1004, '2026-03-04', 8.00, 'Atención al usuario y conducción defensiva');

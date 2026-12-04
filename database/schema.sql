-- ============================================================================
-- Sistema Distribuido de Gestión Académica para Academias de Conducción
-- Universidad INCCA de Colombia - Ingeniería de Sistemas (2026)
-- Script de creación de la base de datos (Modelo Relacional - Sección 4.2)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS academia_conduccion
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE academia_conduccion;

-- 1. Tabla de usuarios del sistema (autenticación y roles)
CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    rol ENUM('admin', 'docente') NOT NULL DEFAULT 'docente',
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Tabla de estudiantes (sujeta a fragmentación horizontal A-M / N-Z en clúster)
CREATE TABLE IF NOT EXISTS estudiantes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    documento VARCHAR(30) NOT NULL UNIQUE,
    nombre VARCHAR(120) NOT NULL,
    telefono VARCHAR(30) NOT NULL,
    correo VARCHAR(120) NOT NULL,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_estudiantes_nombre (nombre),
    INDEX idx_estudiantes_documento (documento)
) ENGINE=InnoDB;

-- 3. Tabla de docentes / instructores
CREATE TABLE IF NOT EXISTS docentes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    documento VARCHAR(30) NOT NULL UNIQUE,
    nombre VARCHAR(120) NOT NULL,
    especialidad VARCHAR(120) NOT NULL,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_docentes_nombre (nombre)
) ENGINE=InnoDB;

-- 4. Tabla de cursos de conducción
CREATE TABLE IF NOT EXISTS cursos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL,
    categoria_licencia VARCHAR(20) NOT NULL,
    horas_requeridas INT NOT NULL CHECK (horas_requeridas > 0),
    docente_id INT NOT NULL,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_cursos_docente
        FOREIGN KEY (docente_id) REFERENCES docentes(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB;

-- 5. Tabla de matrículas (relación N:M entre estudiantes y cursos)
CREATE TABLE IF NOT EXISTS matriculas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    estudiante_id INT NOT NULL,
    curso_id INT NOT NULL,
    fecha DATE NOT NULL,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_estudiante_curso (estudiante_id, curso_id),
    CONSTRAINT fk_matriculas_estudiante
        FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_matriculas_curso
        FOREIGN KEY (curso_id) REFERENCES cursos(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB;

-- 6. Tabla de asistencias (control de horas académicas y prácticas)
CREATE TABLE IF NOT EXISTS asistencias (
    id INT AUTO_INCREMENT PRIMARY KEY,
    matricula_id INT NOT NULL,
    fecha DATE NOT NULL,
    horas DECIMAL(5,2) NOT NULL CHECK (horas > 0),
    observacion VARCHAR(255) DEFAULT NULL,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_asistencias_matricula
        FOREIGN KEY (matricula_id) REFERENCES matriculas(id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    INDEX idx_asistencias_fecha (fecha)
) ENGINE=InnoDB;

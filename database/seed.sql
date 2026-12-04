-- ============================================================================
-- Script de datos de ejemplo (Seed)
-- Sistema Distribuido de Gestión Académica para Academias de Conducción
-- Credenciales de prueba:
--   Administrador : usuario = admin          | clave = admin123
--   Docente       : usuario = docente_carlos | clave = docente123
--   Docente       : usuario = docente_laura  | clave = docente123
-- ============================================================================

USE academia_conduccion;

-- 1. Usuarios del sistema (hashes generados con Werkzeug scrypt)
INSERT INTO usuarios (id, username, password_hash, rol) VALUES
(1, 'admin', 'scrypt:32768:8:1$GQUisiQuGXAKoH44$ba3e04f6b2be79a62a9937493c66a30165acc62dd791e5a354b65578a4c900e4775541dfc9ceef99b2796c039f3f653909da9ef5974fc897f53625a3b0929881', 'admin'),
(2, 'docente_carlos', 'scrypt:32768:8:1$7KZuTBqqwgIBIc5J$8ba2e781e8a517bb9810733ea4ec3a6d6ad1911b62ca2bdaf1c421515ae83635a930cbcd22b8e70df9bcfaa1be469f419865cd73c56d57b9ce4249bafa5f0f57', 'docente'),
(3, 'docente_laura', 'scrypt:32768:8:1$7KZuTBqqwgIBIc5J$8ba2e781e8a517bb9810733ea4ec3a6d6ad1911b62ca2bdaf1c421515ae83635a930cbcd22b8e70df9bcfaa1be469f419865cd73c56d57b9ce4249bafa5f0f57', 'docente')
ON DUPLICATE KEY UPDATE rol = VALUES(rol);

-- 2. Docentes e instructores
INSERT INTO docentes (id, documento, nombre, especialidad) VALUES
(1, '79450120', 'Carlos Andrés Méndez', 'Normativa Vial y Teoría'),
(2, '52890341', 'Laura Sofía Gómez', 'Práctica Vehículo Liviano (B1 / C1)'),
(3, '80112456', 'Javier Eduardo Torres', 'Práctica Motocicleta (A2)'),
(4, '1014223890', 'Diana Marcela Ríos', 'Transporte Público y Carga (C2)')
ON DUPLICATE KEY UPDATE nombre = VALUES(nombre), especialidad = VALUES(especialidad);

-- 3. Cursos de conducción (según categorías de licencia en Colombia)
INSERT INTO cursos (id, nombre, categoria_licencia, horas_requeridas, docente_id) VALUES
(1, 'Conducción Motocicleta Urbana', 'A2', 43, 3),
(2, 'Automóvil Particular Integral', 'B1', 50, 2),
(3, 'Servicio Público Liviano', 'C1', 60, 1),
(4, 'Vehículos Rígidos y Carga', 'C2', 70, 4)
ON DUPLICATE KEY UPDATE nombre = VALUES(nombre), horas_requeridas = VALUES(horas_requeridas);

-- 4. Estudiantes (4 en fragmento A-M y 4 en fragmento N-Z)
INSERT INTO estudiantes (id, documento, nombre, telefono, correo) VALUES
-- Fragmento A-M (Nodo A / Primario)
(1, '1018452310', 'Ana María Beltrán', '3104567890', 'ana.beltran@correo.edu.co'),
(2, '1020789123', 'Camilo José Duarte', '3157891234', 'camilo.duarte@correo.edu.co'),
(3, '1032456987', 'Daniela Fernanda López', '3006543210', 'daniela.lopez@correo.edu.co'),
(4, '1015987321', 'Felipe Andrés Moreno', '3209876543', 'felipe.moreno@correo.edu.co'),
-- Fragmento N-Z (Nodo B)
(5, '1022334455', 'Natalia Valentina Ortiz', '3112233445', 'natalia.ortiz@correo.edu.co'),
(6, '1019887766', 'Óscar Iván Pardo', '3129988776', 'oscar.pardo@correo.edu.co'),
(7, '1030556677', 'Paula Andrea Quintero', '3185566778', 'paula.quintero@correo.edu.co'),
(8, '1026112233', 'Sofía Alejandra Vargas', '3141122334', 'sofia.vargas@correo.edu.co')
ON DUPLICATE KEY UPDATE nombre = VALUES(nombre), telefono = VALUES(telefono), correo = VALUES(correo);

-- 5. Matrículas
INSERT INTO matriculas (id, estudiante_id, curso_id, fecha) VALUES
(1, 1, 2, '2026-02-10'),
(2, 2, 1, '2026-02-12'),
(3, 3, 3, '2026-02-15'),
(4, 4, 2, '2026-02-18'),
(5, 5, 1, '2026-02-20'),
(6, 6, 4, '2026-02-22'),
(7, 7, 2, '2026-03-01'),
(8, 8, 3, '2026-03-03')
ON DUPLICATE KEY UPDATE fecha = VALUES(fecha);

-- 6. Asistencias (registro de horas teóricas y prácticas)
INSERT INTO asistencias (id, matricula_id, fecha, horas, observacion) VALUES
(1,  1, '2026-02-11', 4.00, 'Clase teórica: Código Nacional de Tránsito'),
(2,  1, '2026-02-14', 6.00, 'Práctica en pista: control de embrague y giro'),
(3,  1, '2026-02-19', 8.00, 'Conducción urbana asistida'),
(4,  2, '2026-02-13', 5.00, 'Teoría de seguridad activa en motocicleta'),
(5,  2, '2026-02-17', 6.00, 'Práctica de slalom y frenado de emergencia'),
(6,  3, '2026-02-16', 10.00, 'Módulo teórico transporte público'),
(7,  3, '2026-02-24', 12.00, 'Práctica en ruta comercial'),
(8,  4, '2026-02-20', 4.00, 'Inducción mecánica básica'),
(9,  5, '2026-02-21', 8.00, 'Equilibrio y maniobras básicas A2'),
(10, 5, '2026-02-28', 10.00, 'Recorrido práctico en vía secundaria'),
(11, 6, '2026-02-25', 14.00, 'Normativa de carga y pesos máximos'),
(12, 7, '2026-03-02', 6.00, 'Señalización vial y primeros auxilios'),
(13, 8, '2026-03-04', 8.00, 'Atención al usuario y conducción defensiva')
ON DUPLICATE KEY UPDATE horas = VALUES(horas), observacion = VALUES(observacion);

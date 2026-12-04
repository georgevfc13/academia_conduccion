-- ============================================================================
-- Consultas SQL de demostración y verificación (Secciones 4.2, 5.5 y 5.6)
-- ============================================================================

USE academia_conduccion;

-- 1. Consulta agregada de horas acumuladas por estudiante y curso (Sección 4.2)
SELECT
    e.nombre,
    c.nombre AS curso,
    SUM(a.horas) AS horas_cumplidas,
    c.horas_requeridas
FROM asistencias a
JOIN matriculas m ON m.id = a.matricula_id
JOIN estudiantes e ON e.id = m.estudiante_id
JOIN cursos c ON c.id = m.curso_id
GROUP BY e.id, c.id;

-- 2. Verificación de estudiantes registrados desde la web (Sección 5.5 y 5.6)
SELECT * FROM estudiantes;

-- 3. Resumen de progreso porcentual de cada estudiante matriculado
SELECT
    e.documento,
    e.nombre AS estudiante,
    c.categoria_licencia AS categoria,
    c.nombre AS curso,
    COALESCE(SUM(a.horas), 0) AS horas_cumplidas,
    c.horas_requeridas,
    ROUND(COALESCE(SUM(a.horas), 0) * 100.0 / c.horas_requeridas, 1) AS porcentaje_avance
FROM matriculas m
JOIN estudiantes e ON e.id = m.estudiante_id
JOIN cursos c ON c.id = m.curso_id
LEFT JOIN asistencias a ON a.matricula_id = m.id
GROUP BY m.id, e.documento, e.nombre, c.categoria_licencia, c.nombre, c.horas_requeridas
ORDER BY e.nombre;

-- 4. Consulta de carga por docente
SELECT
    d.nombre AS docente,
    d.especialidad,
    COUNT(DISTINCT c.id) AS total_cursos,
    COUNT(DISTINCT m.id) AS total_matriculados
FROM docentes d
LEFT JOIN cursos c ON c.docente_id = d.id
LEFT JOIN matriculas m ON m.curso_id = c.id
GROUP BY d.id, d.nombre, d.especialidad;

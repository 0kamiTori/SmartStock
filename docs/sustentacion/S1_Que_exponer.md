# Qué exponer en la sustentación

*Grupo D192P · Julian Hernando Perez Villamizar · John Eduardo Ortiz Castellanos · Juan David Paredes Cubides · SmartStock AI 0.3.0 · 05/12/2026*

## 1. Mensaje central

Una frase que los tres deben poder decir de memoria:

> "SmartStock AI pronostica el consumo de inventario de cada producto, sugiere cuánto pedir para cumplir el 90 % de servicio y permite auditar el inventario de almacenes, con acceso por roles. Todo el proceso es verificable y reproducible, pero los datos son sintéticos: demostramos el procedimiento, no un beneficio económico."

## 2. Estructura de la exposición (15 minutos)

| # | Contenido | Quién | Evidencia que se puede mostrar |
|---:|---|---|---|
| 1 | Problema, usuario (encargado de inventario) y alcance (qué sí y qué no) | Julian | Informe 01, secciones 2–3 y 8 |
| 2 | Metodologías: CRISP-DM para la IA y cascada para la app | Julian | `CRISP_DM.md`, informes 01–09 |
| 3 | Negocio: 90 % por producto, pedidos cada 3–5 días, llegada el día del plazo | Julian | Informe 01, secciones 5–6 |
| 4 | Datos y preparación: 12 SKU, 150 días, variables sin fuga | Julian | Informes 02 y 03 |
| 5 | Modelos: promedio de 28 días, Ridge, árbol, bosque | John | Informe 04, sección 3 |
| 6 | Resultado: el bosque gana día a día, pero el promedio gana en plazo | John | Informe 04, sección 6; tabla de validación en la app |
| 7 | Evaluación con datos nuevos y política 1,25 | John | Informe 05, secciones 4.2–4.5 |
| 8 | Reproducibilidad: modelos idénticos byte a byte | John | Informe 04, sección 10 |
| 9 | Arquitectura y despliegue (Render, Vercel, Neon, GitHub) | Juan David | Informe 07, sección 3; informe 09, sección 2 |
| 10 | **Demostración**: acceso → pronóstico → seguimiento → auditoría con roles → verificación → respaldo | Juan David | App en vivo; `docs/capturas/` |
| 11 | Pruebas: 43/43 y el defecto real encontrado | Juan David | Informe 08 |
| 12 | Conclusiones, limitaciones y siguiente paso | Julian | Informe 06, secciones 5–7 |

## 3. Cifras que hay que saber sin mirar

| Tema | Cifra |
|---|---|
| Datos | 12 productos · 150 días (13/05 a 09/10/2026) · 1.997 movimientos · sintéticos |
| Validación (ventana 11/08 a 09/09/2026) | MAE diario: bosque 4,87 · Ridge 4,91 · promedio 28 días 5,23 · árbol 5,34 |
| Consumo en plazo (lo que importa para reponer) | Promedio 28 días **11,26** · Ridge 12,42 · bosque 14,51 · árbol 19,48 |
| Seguimiento con 55 días nuevos | Promedio 28 días 13,9 (WAPE 14,6 %) · bosque 15,3 · Ridge 17,9 · árbol 20,7 |
| Política | Pedido = consumo en plazo + **1,25** × stock de seguridad − stock − recepciones |
| Servicio con 1,25 | Mínimo por producto 96 % (confirmación 1) y 95,3 % (confirmación 2); objetivo 90 % |
| Mejoras rechazadas (fase 10) | Ahorraban 15–40 % de inventario, pero SKU-1007 bajó a 87,8 % |
| Almacenes ficticios | 3 almacenes (Bucaramanga 50 %, Floridablanca 30 %, Girón 20 %) · 48 ubicaciones-producto |
| ABC | A hasta el 80 % del valor consumido, B hasta el 95 %, C el resto · conteo A cada 30 días, B 90, C 180 |
| Seguridad | PBKDF2 con 240.000 iteraciones · sesión de 8 h · 5 fallos = bloqueo de 5 min · 3 roles |
| Pruebas | 43 (16 + 3 + 14 + 10), todas aprobadas |
| Restauración | Datos reales de Neon restaurados idénticos en PostgreSQL y SQLite en 11,7 s |

## 4. Lo que hay que mostrar en la demostración (lista de chequeo)

- [ ] La pantalla de inicio de sesión: nada se ve sin cuenta.
- [ ] Un pronóstico con el promedio de 28 días: consumo en plazo, stock de seguridad × 1,25 y pedido sugerido.
- [ ] Que las recepciones pendientes reducen el pedido.
- [ ] El seguimiento del error con datos nuevos.
- [ ] Que la cuenta de consulta **no** puede auditar.
- [ ] El auditor crea una auditoría a ciegas y cuenta.
- [ ] El auditor **no** puede cerrar (separación de funciones).
- [ ] Un aprobador distinto cierra en la **otra** plataforma (la misma base).
- [ ] El IRA, la exactitud en valor y el kárdex.
- [ ] Verificar la integridad (cadena SHA-256).
- [ ] La sección de seguridad: el registro de accesos y la descarga del respaldo.

## 5. Lo que NO se debe afirmar

- Que la app ahorra dinero o mejora el servicio en una empresa real: **no está medido**.
- Que los datos son reales.
- Que el bosque aleatorio "es el mejor modelo" sin aclarar para qué métrica.
- Que se reentrenó con los datos nuevos: **no se hizo**, a propósito.
- Que la app hace inspección visual, gestiona flotas o sigue conductores: está **fuera del alcance**.
- Que la seguridad es "de producción": faltan el doble factor, la recuperación de contraseña y el límite de peticiones por IP.

## 6. Material de apoyo en la entrega

| Material | Dónde |
|---|---|
| Guion con el reparto por persona | `docs/GUION_SUSTENTACION.md` |
| Presentación reestructurada (30 diapositivas: 24 de exposición y 6 de anexo, con notas por presentador) | `docs/SmartStock_AI_Presentacion_Sustentacion.pptx` |
| Preguntas probables con respuesta | `docs/sustentacion/S2_Preguntas_probables_del_profesor.md` |
| Temas de estudio | `docs/sustentacion/S3_Que_estudiar.md` |
| Informes CRISP-DM (01–06) y cascada (07–09) | `docs/entrega/` (.md y .docx) |
| Capturas de la app | `docs/capturas/` |
| Evidencia de la restauración | `docs/evidencias/prueba_restauracion_2026-12-05.json` |
| Registro de cambios | `INFORME_CAMBIOS.md`, `CAMBIOS.md` |

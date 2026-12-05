# Registro de desarrollo

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides*

## 0.3.0-docs · 05/12/2026 — documentación

- Informes 01–06 actualizados a 0.3.0, con integrantes y capturas; guion para tres integrantes; `docs/sustentacion/` (qué exponer, preguntas probables, qué estudiar). Sin cambios de código.

## 0.3.0 · 05/12/2026 — inicio de sesión y roles, respaldo y restauración probados, reproducción del entrenamiento

- Nuevo `auth.py`: usuarios, contraseñas PBKDF2, sesiones en base de datos, bloqueo por intentos, roles consulta/auditor/aprobador, registro de accesos, gestión por consola.
- `app.py`: todas las rutas /api exigen sesión y rol; cookies seguras; rutas de login, logout, cambio de contraseña, respaldo, usuarios y accesos.
- `almacenes.py`: auditor y aprobador salen de la sesión; separación de funciones (quien crea no cierra); columna `created_by` con migración automática.
- Nuevo `respaldo.py`: exportar/verificar/restaurar (SQLite y PostgreSQL), nunca sobrescribe. Restauración probada con los datos reales de Neon (`docs/evidencias/`).
- `training/reproduccion_2026-12-05/`: el entrenamiento reproducido da modelos idénticos byte a byte a los activos y las mismas métricas.
- `static/index.html`: pantalla de acceso, barra de usuario, cambio de contraseña, controles según rol y sección "Seguridad y respaldo".
- Nuevo `tests_seguridad.py` (10). Corregido un defecto hallado por las pruebas: los intentos fallidos no se guardaban (la transacción se deshacía al lanzar el error).
- Modelos, pesos, política de reposición y pronósticos sin cambios. Versión anterior: etiqueta `v0.2.0` y `versiones_previas/0.2.0/`.

## 0.2.0 · 05/12/2026 — almacenes ficticios y auditorías (ampliación de alcance aprobada por el usuario)

- Nuevo `almacenes.py` y `data/almacenes.json`: inventario por ubicación en 3 almacenes ficticios, ABC, cobertura, auditorías por conteo cíclico (a ciegas, tolerancia, simulación sintética), cierre con IRA y valor, ajustes con kárdex, conciliación y cadena de huellas SHA-256.
- `core.py`: el almacén se crea al iniciar `Store`; el adaptador PostgreSQL devuelve el id de `audits` y `movements` y usa un bloqueo consultivo como `BEGIN IMMEDIATE`.
- `app.py`: 12 rutas nuevas. `static/index.html`: pestaña "Almacenes y auditoría".
- Nuevo `tests_almacenes.py` (14 pruebas). Sin cambios en modelos, pesos, política de reposición ni pronósticos. Versión anterior: etiqueta `v0.1.6` y `versiones_previas/0.1.6/`.

## 0.1.6 · 05/12/2026 — Vercel acepta el dominio principal del proyecto

- `app.py`: con `VERCEL=1` se acepta el dominio de la petición; los POST siguen exigiendo el mismo origen.

## 0.1.5 · 05/12/2026 — despliegue en Render y Vercel con base en Neon

- `core.py`: base PostgreSQL opcional (`DATABASE_URL`); sin ella, SQLite como antes. Siembra opcional de la demostración (`SMARTSTOCK_SEED_DEMO`).
- `app.py`: enrutamiento común para el servidor local y WSGI (Vercel); dominios públicos por variables de entorno; importación desactivable (`SMARTSTOCK_ALLOW_IMPORT`).
- Nuevos: `render.yaml`, `vercel.json`, `.vercelignore`, `.gitignore`, `.python-version`, `DESPLIEGUE.md`. `requirements.txt` añade `psycopg[binary]`.
- Sin cambios en modelos, pesos, política de reposición ni alcance. Versión anterior en `versiones_previas/0.1.4/`.

## Entrega · 05/12/2026 — informes CRISP-DM (fases 4-6) y Cascada (fases 3-5)

- Nuevos `docs/entrega/01` a `06` (.md y .docx). Sin cambios en código, modelos ni datos.

## 0.1.4 · 04/12/2026 — revisión visual, materiales de sustentación y orden del entregable

- Pantalla (revisada en navegador, escritorio y móvil): el historial muestra recepciones pendientes y stock de seguridad; aviso de por qué un mismo producto puede dar pedidos distintos; errores del seguimiento con un decimal. `app.py` responde 204 a `/favicon.ico` (evita un 404 en consola).
- `CRISP_DM.md` actualizado con fases 6 a 10; nuevo `docs/GUION_SUSTENTACION.md`; nueva presentación `docs/SmartStock_AI_Modelado_Inventario_v0.1.4.pptx`.
- `MANIFEST_SHA256.csv` regenerado; nota sobre `entrenar_primer_modelo.py` en el README. Versión anterior en `versiones_previas/0.1.3/`.

## Fase 10 · 04/12/2026 — mejoras opcionales evaluadas, ninguna adoptada

- Nuevo `training/fase_10/`: método híbrido (no apto: +1,2 % no significativo en estable, peor en crecimiento y caída); stock de seguridad por SKU y fórmula plazo + revisión (fallan la confirmación con semillas nuevas: SKU por debajo del 90 %). Se mantiene 1,25 global y mean_28. Sin cambios en la app.

## 0.1.3 · 04/12/2026 — datos de demostración y seguimiento del error

- Nuevo `training/demo/generar_datos_demo.py` y `data/demo/`: 55 días sintéticos (10/10 a 03/12/2026), importados en la base local (respaldo en `versiones_previas/runtime_antes_demo/`).
- `core.py`: `predict_path` (pronóstico recursivo reutilizado por `forecast`, sin cambio de resultados: 48/48 idénticos) y `tracking()`. `app.py`: `GET /api/tracking`. Pantalla: sección "Seguimiento del pronóstico".
- Pruebas: `test_tracking_empty_then_no_leak` y la ruta nueva en la prueba de cabecera Host. Sin cambios en modelos, pesos, política ni alcance. Versión anterior en `versiones_previas/0.1.2/`.

## 0.1.2 · 04/12/2026 — stock de seguridad × 1,25 (aprobado por el usuario)

- `core.py`: el pedido sugerido usa 1,25 × el stock de seguridad del catálogo (`SAFETY_MULTIPLIER`). La respuesta incluye `safety_stock_catalog` y `safety_multiplier`; `safety_stock` es el valor aplicado. La pantalla muestra el stock de seguridad aplicado.
- Motivo: fase 9 (simulación sintética) con los datos del usuario: 90 % de servicio en cada producto, pedidos cada 3 a 5 días, llegada el día del plazo. Con 1,0, dos SKU quedaban en 88–89 % con pedidos cada 5 días y demanda creciente.
- Nueva prueba `test_safety_multiplier_in_order`; con multiplicador 1,0 la sugerencia es idéntica a 0.1.1 en 48 casos. Versión anterior en `versiones_previas/0.1.1/`.

## Fase 9 · 04/12/2026 — elección del multiplicador con pedidos cada 3-5 días

- Nuevo `training/fase_09/`: protocolo fijado; selección (semillas 9000+) y confirmación (9500+). Resultado: k = 1,25 (mínimo por SKU 96 % en la confirmación). La variante que cubre plazo + días hasta el siguiente pedido lograría lo mismo con menos inventario; solo informativa.

## Fase 8 · 04/12/2026 — sensibilidad: llegada en el día L, objetivo 90 %

- Nuevo `training/fase_08/`: protocolo fijado, simulador (reutiliza la fórmula de la fase 7), rejilla fina de k y revisión diaria/semanal.
- Resultado (sintético): con revisión diaria, k = 0,2 da ≥ 90 % de servicio agregado en los tres escenarios con ≈29 % del inventario de k = 1; para que cada SKU llegue al 90 % hacen falta k = 0,75 (mean_28). Revisión semanal: k = 1,5. No se cambia la política de la app.

## Fase 7 · 04/12/2026 — simulación de la política de reposición

- Nuevo `training/fase_07/`: protocolo fijado, simulador diario de la fórmula de la app con k × stock de seguridad (0 a 2), ventas perdidas y resultados.
- Resultado (sintético): el tamaño del stock de seguridad pesa más que el método de pronóstico; k = 0,5 logra ≈98 % de servicio con la mitad del inventario de k = 1. No se cambia la política de la app.

## Fase 6 · 04/12/2026 — evaluación en período sintético nuevo

- Nuevo `training/fase_06/`: protocolo fijado antes de los datos, generador calibrado hasta 09/09/2026, evaluador y resultados.
- Resultado: ningún modelo aprendido supera a mean_28 en consumo en plazo según la regla fijada; mean_28 se mantiene para reposición. Sin cambios en la app ni en los modelos.

## 0.1.1 · 04/12/2026 — robustez y pruebas de consistencia

- Corrige cuatro defectos comprobados: `csv` no textual daba 500 (ahora 400); fila incompleta daba un mensaje técnico (ahora indica la línea); `pending_receipts: true` se aceptaba como 1 (ahora 400); las rutas GET no validaban la cabecera Host (ahora 403).
- Añade 4 pruebas a `tests.py` y crea `tests_consistencia.py` (paridad de variables, paridad del pronóstico recursivo y reproducción de métricas publicadas, solo inferencia).
- Sin cambios en pesos, datos, métricas, política de reposición ni alcance (SHA-256 de `models/` y `data/` comprobados).
- Versiones anteriores en `versiones_previas/0.1.0/`. Detalle completo en `INFORME_CAMBIOS.md`.

## 0.1.0 · 30/11/2026

- Alcance vigente: inventario predictivo. Se actualizan presentación, pitch e informes vigentes para reflejar esta decisión.
- Se conservaron pesos y métricas de los tres modelos. No se realizó una nueva evaluación del test ni se modificaron resultados para adaptarlos a la interfaz.
- Se implementaron UI, API local, SQLite, escenarios y registro de versiones. Esto permite usar los pronósticos, pero no demuestra beneficios operativos.
- La importación exige continuidad y no modifica registros anteriores. Evita interpretar silenciosamente faltantes como cero, a costa de exigir corrección de la fuente.
- Se propone una fórmula de pedido con stock de seguridad y recepciones pendientes. Su validación económica está pendiente.
- Se mantienen las fechas de dato y ajuste visibles. Los datos de demostración no se presentan como inventario actual.
- Se añadieron pruebas de inferencia, persistencia, importación atómica, validación y HTTP. El resultado de esas pruebas se guarda al empaquetar.

# Qué estudiar para la sustentación

*Grupo D192P · Julian Hernando Perez Villamizar · John Eduardo Ortiz Castellanos · Juan David Paredes Cubides · SmartStock AI 0.3.0 · 05/12/2026*

Este plan organiza el estudio en temas comunes (los tres deben dominarlos) y en temas por bloque (quien expone ese bloque debe dominarlos a fondo; los demás, entenderlos). Cada tema indica dónde está en el proyecto.

## 1. Temas comunes (los tres)

| Tema | Qué deben poder explicar | Dónde estudiarlo |
|---|---|---|
| Alcance | Qué hace y qué no hace la app; por qué los datos son sintéticos | `README.md`, informe 01 (sección 8) |
| Flujo completo | Datos → variables → modelo → consumo en plazo → pedido sugerido → revisión humana | Informe 06, sección 2 |
| Resultado principal | Por qué se recomienda el promedio de 28 días aunque el bosque tenga menor error diario | Informe 04, sección 6 |
| Fórmula del pedido | `consumo en plazo + 1,25 × stock de seguridad − stock − recepciones pendientes` | Informe 07, sección 6 |
| Limitaciones | Datos sintéticos, beneficio no medido, seguridad no de producción | Informe 06, sección 7 |
| Uso de la app | Saber hacer la demostración completa con los tres roles | `docs/GUION_SUSTENTACION.md` |

**Ejercicio:** cada integrante explica en 1 minuto, sin mirar, el flujo completo y el resultado principal.

## 2. Julian — negocio, datos y metodología

**Conceptos:**
- **CRISP-DM:** las 6 fases (negocio, datos, preparación, modelado, evaluación, despliegue), qué sale de cada una y por qué es iterativo.
- **Cascada:** fases (requisitos, diseño, desarrollo, pruebas, despliegue); ventajas (orden, documentación) y desventajas (rigidez). Por qué se combinó con CRISP-DM.
- **Tasa de servicio** frente a nivel de servicio por ciclo; por qué se exige por producto.
- **Stock de seguridad, punto de reorden, plazo de entrega** (*lead time*) y revisión periódica (pedidos cada 3–5 días).
- **Venta censurada:** por qué la venta registrada no siempre es la demanda.
- **Datos sintéticos:** para qué sirven (probar el procedimiento) y para qué no (medir un beneficio real).
- **Ética y honestidad de los resultados:** no afirmar lo que no se midió.

**Archivos:** informes 01, 02 y 03 (fases 1 a 3 de CRISP-DM), `CRISP_DM.md` (secciones 1–3), `data/catalogo_parametros.csv`, `data/lead_times.json`.

**Preguntas para practicar:** 1–7, 10, 32 y 44 de S2.

## 3. John — modelado y evaluación

**Conceptos:**
- **Regresión Ridge:** regresión lineal con penalización L2; qué hace alpha (alpha = 10).
- **Árbol de regresión (CART):** divisiones por variable y umbral; la profundidad y el tamaño de hoja controlan el sobreajuste.
- **Bosque aleatorio:** muchos árboles con muestras y variables al azar, cuyas predicciones se promedian; por qué reduce la varianza. Semilla 42.
- **Validación temporal:** por qué no se mezclan los días al azar; cortes de origen fijo.
- **Pronóstico recursivo** y acumulación del error.
- **Métricas:** MAE, RMSE, WAPE y sesgo; cuándo conviene cada una; por qué el consumo en plazo es la métrica de negocio.
- **Sobreajuste**, test consumido y conjunto de confirmación; por qué no se reutiliza un test.
- **Protocolo congelado** con huella SHA-256; regla de decisión fijada antes (mejora ≥ 5 % con evidencia).
- **Simulación de inventario:** réplicas, escenarios y semillas; cómo se eligió el 1,25.
- **Reproducibilidad:** qué significa "idéntico byte a byte" y por qué importa.

**Archivos:** informes 04 y 05 completos, `training/entrenar_experimento_03.py`, `training/reproduccion_2026-12-05/resultado_comparacion.json`, `data/metrics.json`, `tests_consistencia.py`.

**Preguntas para practicar:** 8, 9, 12–23 y 42 de S2.

## 4. Juan David — aplicación, seguridad y despliegue

**Conceptos:**
- **Arquitectura en capas** (presentación, servicio y lógica, persistencia); qué hace cada módulo.
- **HTTP y API REST:** GET/POST, JSON y códigos 200, 400, 401, 403, 404 y 500.
- **Bases de datos:** SQLite frente a PostgreSQL; transacciones (todo o nada); por qué el error de inicio de sesión debía lanzarse **después** de confirmar la transacción.
- **Inventario:** conteo cíclico, ABC (Pareto 80/95), conteo a ciegas, tolerancia, IRA, exactitud en valor, kárdex, conciliación.
- **Integridad:** función hash SHA-256 y cadena de huellas (como en un registro encadenado); qué detecta y qué no.
- **Autenticación y autorización:**
  - hash de contraseñas con PBKDF2, sal e iteraciones;
  - token de sesión;
  - cookies HttpOnly, SameSite y Secure;
  - bloqueo por intentos;
  - roles jerárquicos;
  - separación de funciones.
- **Ataques que se mitigan:** fuerza bruta, CSRF (Origin + SameSite), XSS (CSP + HttpOnly), *DNS rebinding* (validación de Host) y robo de la base (hashes, no contraseñas).
- **Despliegue:** GitHub → Render y Vercel (despliegue continuo); Neon (PostgreSQL gestionado); variables de entorno para los secretos; HTTPS.
- **Respaldo y restauración:** por qué un respaldo no vale si no se prueba la restauración; RPO/RTO a nivel conceptual; restauración a un instante pasado en Neon.
- **Pruebas:** unitarias, de integración, HTTP, de regresión y de paridad; qué cubre cada una de las 4 suites.

**Archivos:** informes 07, 08 y 09; `app.py`, `auth.py`, `almacenes.py`, `respaldo.py`; `API.md`; `DESPLIEGUE.md`; `tests_seguridad.py`; `docs/evidencias/`.

**Preguntas para practicar:** 11, 24–31, 33–41 y 43 de S2.

## 5. Glosario rápido

| Término | Significado en el proyecto |
|---|---|
| SKU | Código de un producto (12 en total) |
| Plazo (*lead time*) | Días entre hacer el pedido y recibirlo |
| Consumo en plazo | Unidades que se esperan vender durante el plazo |
| Stock de seguridad | Colchón para cubrir la incertidumbre; en la app, 1,25 × el del catálogo |
| Origen del pronóstico | Último día con datos reales desde el que se pronostica |
| Rezago (*lag*) | Venta de N días atrás usada como variable |
| MAE / RMSE / WAPE | Error medio en unidades / error que castiga los errores grandes / error total en porcentaje |
| Sesgo | Si el método sobreestima (+) o subestima (−) en promedio |
| Sobreajuste | Funcionar bien solo con los datos usados para elegir |
| Protocolo congelado | Reglas de evaluación fijadas y selladas con SHA-256 antes de ver los resultados |
| IRA | Porcentaje de líneas contadas dentro de la tolerancia |
| Kárdex | Registro de movimientos (aquí, los ajustes de auditoría) |
| PBKDF2 | Función lenta para guardar contraseñas como hash |
| CSRF | Ataque que usa la sesión del usuario desde otro sitio |
| 401 / 403 | Sin sesión / sesión sin permiso |
| Neon | Servicio de PostgreSQL en la nube |
| Render / Vercel | Plataformas donde está publicada la app |

## 6. Plan de estudio sugerido (3 sesiones)

| Sesión | Duración | Actividad |
|---|---|---|
| 1 | 2 h | Cada uno lee los informes de su bloque y el glosario. Juntos, recorren la app en la nube con las 4 cuentas. |
| 2 | 2 h | Ensayo completo del guion, cronometrado (15 min). Cada uno practica las preguntas de su bloque en voz alta. |
| 3 | 1,5 h | Simulacro: dos hacen de jurado con las preguntas de S2, en desorden, incluidas las "trampa". Ensayo de los planes B (Vercel y local). |

## 7. Lista final el día de la sustentación

- [ ] Render despierto 30 minutos antes; Vercel abierto de respaldo.
- [ ] Las cuentas a mano (no en un archivo compartido).
- [ ] 43/43 pruebas ejecutadas esa mañana.
- [ ] Capturas de `docs/capturas/` listas por si no hay red.
- [ ] Cada uno sabe sus cifras de la tabla de S1.

# Cascada · Fase 3: Informe de desarrollo

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides · Versión del proyecto 0.3.0 · 05/12/2026*

## 1. Propósito

Este informe documenta la implementación de la aplicación SmartStock AI (versión 0.3.0): qué se construyó, cómo se organiza el código, qué requisitos cubre, cómo se ve y cómo evolucionó.

## 2. Requisitos implementados (trazabilidad)

| Requisito | Implementación | Archivo |
|---|---|---|
| Consultar productos con su stock y la fecha del último dato | `Store.products()`, `GET /api/products` | `core.py`, `app.py` |
| Pronosticar 30 días con cuatro métodos | `Store.forecast()`, `predict_path()`, `POST /api/forecast` | `core.py` |
| Calcular el consumo en plazo y el pedido sugerido | Fórmula con 1,25 × stock de seguridad y recepciones pendientes | `core.py` |
| Estimar la fecha condicional de agotamiento | Pronóstico acumulado comparado con el stock | `core.py` |
| Importar ventas nuevas sin corromper la historia | `Store.import_csv()`, atómica y validada; `POST /api/import` | `core.py` |
| Guardar y exportar escenarios | Tabla `forecasts`; `GET /api/history`, `GET /api/export` (CSV) | `core.py`, `app.py` |
| Medir el error real con datos nuevos | `Store.tracking()`, `GET /api/tracking` | `core.py` |
| Ver almacenes ficticios, sus ubicaciones y su stock | `Warehouses.overview()` y `detail()`; `GET /api/warehouses` | `almacenes.py` |
| Auditar con conteo cíclico, ABC, conteo a ciegas y tolerancia | `create`, `save_counts`, `simulate`, `close`, `void` | `almacenes.py` |
| Medir la exactitud del inventario (IRA) y aplicar ajustes con kárdex | `summarize()`, tabla `movements` | `almacenes.py` |
| Detectar alteraciones de auditorías cerradas | Cadena de huellas SHA-256; `GET /api/audits/verify` | `almacenes.py` |
| Conciliar las ubicaciones con el histórico | `reconciliation()`, `GET /api/reconciliation` | `almacenes.py` |
| Acceso con usuario, contraseña y rol | Clase `Auth`; `POST /api/login` y `/api/logout` | `auth.py`, `app.py` |
| Que quien crea una auditoría no pueda aprobarla | Separación de funciones en `close()` | `almacenes.py` |
| Respaldar y restaurar la base | `export_db`, `verify_backup`, `restore`; `GET /api/backup` | `respaldo.py` |
| Funcionar igual en local y en la nube | Adaptador SQLite/PostgreSQL (`_PgConn`), WSGI para Vercel | `core.py`, `app.py` |
| Interfaz web en español, adaptable a móvil | Página única con pestañas | `static/index.html` |
| No enviar compras automáticamente | La sugerencia se muestra para revisión humana | Diseño |

## 3. Arquitectura

```
Navegador (static/index.html)
        │  HTTPS (nube) o HTTP local · JSON · cookie de sesión
        ▼
app.py ── servidor HTTP (local/Render) o WSGI (Vercel)
        │  rutas, sesión y rol, validación de cabeceras, límites de tamaño
        ▼
core.py (Store) ── inferencia, pedido, importación, seguimiento
almacenes.py ───── almacenes, auditorías, IRA, kárdex, cadena de huellas
auth.py ────────── usuarios, contraseñas, sesiones, roles, registro de accesos
respaldo.py ────── exportar, verificar, restaurar
        │
        ▼
SQLite (local)  o  PostgreSQL en Neon (nube)      models/*.json · data/
```

- **Estilo:** monolito ligero de tres capas: presentación (HTML y JavaScript), servicio HTTP con lógica de dominio, y persistencia.
- **Sin frameworks web:** el servidor es el de la biblioteca estándar de Python. El cálculo usa NumPy; la conexión a PostgreSQL, psycopg.
- **Un solo código para dos bases:** el adaptador `_PgConn` traduce las pocas diferencias de SQL. Por ejemplo, `?` pasa a `%s`, y `REAL` a `DOUBLE PRECISION`.

| Módulo | Líneas | Responsabilidad |
|---|---:|---|
| `core.py` | 210 | Variables, inferencia, pronóstico recursivo, pedido, importación, seguimiento, persistencia y adaptador PostgreSQL |
| `almacenes.py` | 311 | Almacenes ficticios, ABC, auditorías, IRA, ajustes, kárdex, conciliación y cadena SHA-256 |
| `auth.py` | 157 | Usuarios, PBKDF2, sesiones, bloqueo, roles, registro de accesos y consola de cuentas |
| `respaldo.py` | 81 | Respaldo con huellas por tabla y restauración en una base vacía |
| `app.py` | 179 | Rutas, control de sesión y rol, seguridad de cabeceras, cookies y WSGI |
| `static/index.html` | 110 | Interfaz: acceso, pronóstico, seguimiento, historial, almacenes, auditorías y seguridad |

## 4. Modelo de datos

| Tabla | Campos principales | Uso |
|---|---|---|
| `daily` | `sku`, `date`, `sales`, `stock` | Historia diaria por producto; solo se añaden días |
| `forecasts` | `id`, `created`, `payload` (JSON) | Escenarios calculados, con versión del modelo y huella de la historia |
| `imports` | `id`, `created`, `rows`, `sha256` | Registro de cada importación |
| `warehouses` | `id`, nombre, tipo, ciudad, participación | Los 3 almacenes ficticios |
| `bin_stock` | almacén, ubicación, `sku`, cantidad | Stock por ubicación (48 filas) |
| `audits` | `id`, almacén, estado, auditor, `created_by`, aprobador, resumen, `seq`, `prev_hash`, `hash` | Auditorías encadenadas |
| `audit_lines` | auditoría, ubicación, `sku`, sistema, contado, nota | Líneas de conteo |
| `movements` | `id`, auditoría, ubicación, `sku`, ajuste | Kárdex de ajustes |
| `users` | `username`, nombre, rol, sal, hash, activo, fallos, bloqueo | Cuentas; la contraseña nunca se guarda en claro |
| `sessions` | hash del token, usuario, vencimiento | Sesiones de 8 horas; solo se guarda el SHA-256 del token |
| `auth_events` | `id`, fecha, usuario, evento | Registro de accesos |

Las tablas se crean solas al primer arranque. En una base existente, las columnas nuevas se agregan automáticamente (por ejemplo, `created_by` en la 0.3.0).

## 5. Interfaz de programación (API)

Todas las rutas `/api/*` exigen sesión, salvo `POST /api/login`. El rol mínimo de cada ruta es este:

| Rol mínimo | Rutas |
|---|---|
| Ninguno | `GET /`, `POST /api/login`, `POST /api/logout` |
| Consulta | `GET /api/products`, `/history`, `/export`, `/metrics`, `/tracking`, `/warehouses`, `/reconciliation`, `/audits`, `/audits/verify`, `/movements`; `POST /api/forecast`; `POST /api/session/password` |
| Auditor | `POST /api/audits`, `/api/audits/{id}/counts`, `/api/audits/{id}/simulate` |
| Aprobador | `POST /api/audits/{id}/close`, `/api/audits/{id}/void`, `/api/import`; `GET /api/backup`, `/api/users`, `/api/auth/events` |

Sin sesión, la respuesta es 401; con un rol insuficiente, 403. El detalle está en `API.md`.

## 6. Lógica principal

**Pronóstico.**
- El promedio de 28 días se fija en el origen.
- Ridge, árbol y bosque pronostican de forma recursiva: cada predicción alimenta los rezagos del día siguiente.
- Las variables se calculan con la misma función usada en el entrenamiento.

**Pedido sugerido.**
```
pedido = máx(0, techo(consumo en plazo + 1,25 × stock de seguridad del catálogo − stock − recepciones pendientes))
```

**Auditoría.**
1. El auditor crea la auditoría, eligiendo el alcance: todo, una clase ABC o una categoría.
2. Cuenta, a ciegas si se marcó esa opción.
3. Un aprobador **distinto** la cierra.
4. Al cerrar, se calculan:
   - el **IRA**: porcentaje de líneas cuya diferencia está dentro de la tolerancia;
   - la exactitud en valor;
   - los faltantes y sobrantes en pesos.
5. Si se aprueba, los ajustes cambian el stock por ubicación y quedan en el kárdex. No cambian el histórico de ventas ni los pronósticos.
6. La huella de cada auditoría cerrada incluye la del cierre anterior, como una cadena: si alguien cambia un dato después, la verificación lo detecta.

**Acceso.**
- **Contraseña:** se guarda como PBKDF2-HMAC-SHA256 con 240.000 iteraciones y una sal por usuario. Así es lenta de adivinar por fuerza bruta.
- **Sesión:** un token aleatorio de 256 bits en una cookie HttpOnly (JavaScript no puede leerla), SameSite=Strict (no viaja desde otros sitios) y Secure en HTTPS.
- **Bloqueo:** 5 intentos fallidos seguidos bloquean la cuenta 5 minutos.

## 7. Seguridad

- Validación de las cabeceras `Host` (defensa contra *DNS rebinding*) y `Origin` en las peticiones POST (defensa contra CSRF).
- Las peticiones exigen JSON y un cuerpo de hasta 4 MB.
- Cabeceras de seguridad:
  - `Content-Security-Policy`;
  - `X-Content-Type-Options: nosniff`;
  - `Cache-Control: no-store`;
  - `Referrer-Policy`.
- Roles jerárquicos y separación de funciones en auditorías.
- Registro de accesos.
- La importación está desactivada en la nube (`SMARTSTOCK_ALLOW_IMPORT=0`).
- La cadena de conexión a Neon solo vive en variables de entorno, nunca en el repositorio.
- Los errores internos devuelven un mensaje genérico.

## 8. Interfaz de usuario (parte visual)

Capturas tomadas el 05/12/2026 con una copia local y los usuarios de demostración.

![Pantalla de inicio de sesión con la explicación de los tres roles](../capturas/01_inicio_sesion.png)

![Pronóstico de SKU-1010 con bosque aleatorio: consumo en plazo, stock de seguridad 1,25 × 155 y pedido sugerido de 190 unidades](../capturas/02_pronostico_y_pedido.png)

![Seguimiento del error: 85 ventanas por método; el promedio de 28 días tiene el menor MAE en plazo (13,9)](../capturas/03_seguimiento_error.png)

![Pestaña de almacenes: tres almacenes ficticios con sus unidades, valor y ubicaciones](../capturas/04_almacenes.png)

![Auditoría abierta vista por el auditor: conteo a ciegas, donde el sistema aparece como "Oculto"](../capturas/05_auditoria_conteo_auditor.png)

![Auditoría cerrada por un aprobador distinto: IRA 75 %, exactitud en valor 99,1 % y mayores diferencias](../capturas/06_auditoria_cerrada_aprobador.png)

![Sección de seguridad y respaldo (solo aprobador): usuarios y registro de accesos](../capturas/07_seguridad_y_respaldo.png)

## 9. Herramientas y entorno de desarrollo

| Elemento | Versión |
|---|---|
| Python | 3.12 (local 3.12.16; Render 3.12.8) |
| NumPy / pandas | 2.3.5 / 3.0.1 |
| psycopg | 3.3.9 (PostgreSQL) |
| Bases de datos | SQLite (local) y PostgreSQL en Neon (nube) |
| Plataformas | GitHub, Render, Vercel |
| Sistema de desarrollo | Windows 11 |

## 10. Historial de versiones

| Versión | Fecha | Cambios principales |
|---|---|---|
| 0.1.0 | 30/11/2026 | Interfaz, API local, SQLite, tres modelos, importación atómica, historial |
| 0.1.1 | 04/12/2026 | Robustez: 4 defectos corregidos; pruebas de consistencia |
| 0.1.2 | 04/12/2026 | Stock de seguridad × 1,25 (aprobado; basado en la fase 9) |
| 0.1.3 | 04/12/2026 | Seguimiento del error; datos sintéticos de demostración |
| 0.1.4 | 04/12/2026 | Historial con recepciones y stock de seguridad; revisión visual |
| 0.1.5 | 05/12/2026 | Despliegue en Render y Vercel con PostgreSQL en Neon |
| 0.1.6 | 05/12/2026 | Corrección del dominio de producción en Vercel |
| 0.2.0 | 05/12/2026 | Almacenes ficticios y auditorías: ABC, conteo cíclico, IRA, kárdex, conciliación y cadena de huellas |
| 0.3.0 | 05/12/2026 | Inicio de sesión y roles, separación de funciones, respaldo y restauración probados, reproducción del entrenamiento |

Las versiones anteriores se conservan en `versiones_previas/` y como etiquetas de git. El detalle está en `CAMBIOS.md` e `INFORME_CAMBIOS.md`.

## 11. Decisiones de diseño y limitaciones

- **Servidor de la biblioteca estándar:** sin dependencias web externas y fácil de ejecutar. En la nube, Render y Vercel ponen el HTTPS delante.
- **Historia de solo agregar:** evita reescribir el pasado, a cambio de exigir que la fuente se corrija antes de importar.
- **Modelos en JSON propios:** reproducibles y sin scikit-learn al ejecutar.
- **Almacenes ficticios:** se derivan del histórico para que cuadren con él. No representan una bodega real.
- **Limitaciones:**
  - sin doble factor de autenticación ni recuperación de contraseña por correo;
  - sin límite de peticiones por dirección IP;
  - los SKU nuevos requieren ampliar el catálogo y reentrenar.

# API local

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides*

GET /: interfaz. GET /api/products: catálogo y última existencia. GET /api/metrics: métricas históricas. GET /api/history: últimas 100 ejecuciones. GET /api/export: esas ejecuciones como CSV.

POST /api/forecast, JSON: {"sku":"SKU-1001","model":"mean_28","pending_receipts":0}. Métodos: mean_28, ridge, decision_tree, random_forest. Devuelve run_id, origen, versión del modelo, huella de historia, 30 días, consumo en plazo, stock, stock de seguridad aplicado (`safety_stock` = `safety_multiplier` × `safety_stock_catalog`; desde 0.1.2 el multiplicador es 1,25), sugerencia y fecha condicional de agotamiento (null si no ocurre en el horizonte).

POST /api/import, JSON: {"csv":"sku,date,sales_qty,ending_stock_balance\n..."}. Máximo 20.000 filas y 4 MB de cuerpo. La importación devuelve filas insertadas y models_retrained=false.

Validación de tipos (desde 0.1.1): `sku` y `model` deben ser texto; `pending_receipts` debe ser número finito no negativo (no se aceptan `true`/`false`); `csv` debe ser texto. Los errores de importación indican la línea física del archivo (la cabecera es la línea 1).

Cabecera Host (desde 0.1.1): todas las rutas, GET y POST, exigen `Host` igual a `127.0.0.1:<puerto>` o `localhost:<puerto>`; en otro caso responden 403. Las POST además rechazan un `Origin` distinto de esos dos. Esto limita ataques de DNS rebinding, pero no es autenticación.

Errores: 400 dato inválido, 403 origen/host no permitido, 404 ruta inexistente, 413 tamaño excedido, 415 tipo no admitido, 500 fallo inesperado. El despliegue local no ofrece autenticación multiusuario. Nunca utilizarlo como servidor público.

GET /api/tracking (desde 0.1.3). Seguimiento del error real del consumo en plazo con los días importados después del 09/10/2026. Cada 7 días desde esa fecha se toma una fecha de corte; cada método pronostica con la historia hasta el corte y se compara con lo vendido en los L días siguientes. Devuelve `by_model` (ventanas, MAE, WAPE, sesgo), `by_sku` (días seguidos, días sin stock, MAE por método), `windows_total`, `windows_censored` (ventanas excluidas por algún día con stock 0) y `notice`. No guarda nada. Sin días posteriores devuelve `windows_total` = 0.

## Almacenes y auditorías (desde 0.2.0)

Almacenes **ficticios** (`data/almacenes.json`) con inventario por ubicación. Todas las rutas aplican las mismas reglas de Host y Origin.

| Método y ruta | Qué hace |
|---|---|
| GET /api/warehouses | Resumen por almacén: unidades, valor, ubicaciones, última auditoría (IRA), líneas pendientes de conteo, productos con cobertura baja. |
| GET /api/warehouses/{id} | Inventario por ubicación: cantidad, valor, clase ABC, último y próximo conteo, cobertura en días. |
| GET /api/reconciliation | Suma por ubicaciones frente al saldo del histórico, por SKU. |
| GET /api/audits | Últimas 100 auditorías con estado, avance y resumen. |
| GET /api/audits/{id} | Detalle. Si está abierta y es a ciegas, `system_qty` y las diferencias van en null. |
| GET /api/audits/{id}/export | CSV de la auditoría (incluye la huella si está cerrada). |
| GET /api/audits/verify | Recalcula la cadena SHA-256 de las auditorías cerradas: `ok`, `audits`, `broken_at`. |
| GET /api/movements?warehouse=ID | Kárdex de ajustes (últimos 200). |
| POST /api/audits | `{"warehouse_id":"ALM-BUC","auditor":"Ana","scope":"all","blind":true,"tolerance_pct":0}`. `scope`: `all`, `due` (pendientes según frecuencia ABC), `A`, `B`, `C` o una categoría. Una sola auditoría abierta por almacén. |
| POST /api/audits/{id}/counts | `{"lines":[{"location":"A-01-N1","sku":"SKU-1001","counted":12,"note":""}]}` |
| POST /api/audits/{id}/simulate | Rellena las líneas sin contar con un conteo **sintético** reproducible (demostración). |
| POST /api/audits/{id}/close | `{"apply_adjustments":true,"approved_by":"Jefe"}`. Exige todas las líneas contadas. Calcula IRA, exactitud en valor, faltantes y sobrantes, por clase ABC; encadena la huella. Con ajustes, actualiza el inventario por ubicación y registra el kárdex. |
| POST /api/audits/{id}/void | `{"reason":"..."}` anula una auditoría abierta. |

IRA (exactitud del registro de inventario) = líneas cuyo |contado − sistema| ≤ tolerancia × sistema, entre líneas contadas. Los ajustes **no** modifican el histórico de ventas que usan los modelos.

## Autenticación, roles y respaldo (desde 0.3.0)

Todas las rutas `/api/*` exigen sesión, salvo `POST /api/login`; sin sesión responden **401**. Con sesión pero sin el rol necesario responden **403**.

| Método y ruta | Rol mínimo | Qué hace |
|---|---|---|
| POST /api/login | — | `{"username":"…","password":"…"}`. Devuelve el usuario y la cookie `ss_session` (HttpOnly, SameSite=Strict, Secure en HTTPS, 8 horas). 5 fallos seguidos bloquean la cuenta 5 minutos. |
| POST /api/logout | — | Borra la sesión. |
| GET /api/session | consulta | Usuario de la sesión actual. |
| POST /api/session/password | consulta | `{"current":"…","new":"…"}` (mín. 10 caracteres). Cierra todas las sesiones del usuario. |
| GET de consulta (productos, pronósticos, almacenes, auditorías, kárdex…) y POST /api/forecast | consulta | Igual que antes. |
| POST /api/audits, /counts, /simulate | auditor | El auditor es el usuario de la sesión (ya no se envía `auditor`). |
| POST /api/audits/{id}/close y /void, POST /api/import | aprobador | El aprobador es el usuario de la sesión. **Separación de funciones:** quien creó la auditoría no puede cerrarla. |
| GET /api/backup | aprobador | Respaldo JSON de todas las tablas con SHA-256 por tabla (sin usuarios ni sesiones). |
| GET /api/users, GET /api/auth/events | aprobador | Usuarios (sin contraseñas) y registro de accesos. |

Roles: consulta < auditor < aprobador. Las contraseñas se guardan como PBKDF2-HMAC-SHA256 (240.000 iteraciones, sal por usuario); de la sesión solo se guarda el SHA-256 del token. Gestión de cuentas: `python auth.py crear|listar|clave|desactivar`. Respaldo por consola: `python respaldo.py exportar|verificar|restaurar`.

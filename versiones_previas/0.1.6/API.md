# API local

GET /: interfaz. GET /api/products: catálogo y última existencia. GET /api/metrics: métricas históricas. GET /api/history: últimas 100 ejecuciones. GET /api/export: esas ejecuciones como CSV.

POST /api/forecast, JSON: {"sku":"SKU-1001","model":"mean_28","pending_receipts":0}. Métodos: mean_28, ridge, decision_tree, random_forest. Devuelve run_id, origen, versión del modelo, huella de historia, 30 días, consumo en plazo, stock, stock de seguridad aplicado (`safety_stock` = `safety_multiplier` × `safety_stock_catalog`; desde 0.1.2 el multiplicador es 1,25), sugerencia y fecha condicional de agotamiento (null si no ocurre en el horizonte).

POST /api/import, JSON: {"csv":"sku,date,sales_qty,ending_stock_balance\n..."}. Máximo 20.000 filas y 4 MB de cuerpo. La importación devuelve filas insertadas y models_retrained=false.

Validación de tipos (desde 0.1.1): `sku` y `model` deben ser texto; `pending_receipts` debe ser número finito no negativo (no se aceptan `true`/`false`); `csv` debe ser texto. Los errores de importación indican la línea física del archivo (la cabecera es la línea 1).

Cabecera Host (desde 0.1.1): todas las rutas, GET y POST, exigen `Host` igual a `127.0.0.1:<puerto>` o `localhost:<puerto>`; en otro caso responden 403. Las POST además rechazan un `Origin` distinto de esos dos. Esto limita ataques de DNS rebinding, pero no es autenticación.

Errores: 400 dato inválido, 403 origen/host no permitido, 404 ruta inexistente, 413 tamaño excedido, 415 tipo no admitido, 500 fallo inesperado. El despliegue local no ofrece autenticación multiusuario. Nunca utilizarlo como servidor público.

GET /api/tracking (desde 0.1.3). Seguimiento del error real del consumo en plazo con los días importados después del 09/10/2026. Cada 7 días desde esa fecha se toma una fecha de corte; cada método pronostica con la historia hasta el corte y se compara con lo vendido en los L días siguientes. Devuelve `by_model` (ventanas, MAE, WAPE, sesgo), `by_sku` (días seguidos, días sin stock, MAE por método), `windows_total`, `windows_censored` (ventanas excluidas por algún día con stock 0) y `notice`. No guarda nada. Sin días posteriores devuelve `windows_total` = 0.

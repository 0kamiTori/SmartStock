# API local

GET /: interfaz. GET /api/products: catálogo y última existencia. GET /api/metrics: métricas históricas. GET /api/history: últimas 100 ejecuciones. GET /api/export: esas ejecuciones como CSV.

POST /api/forecast, JSON: {"sku":"SKU-1001","model":"mean_28","pending_receipts":0}. Métodos: mean_28, ridge, decision_tree, random_forest. Devuelve run_id, origen, versión del modelo, huella de historia, 30 días, consumo en plazo, stock, sugerencia y fecha condicional de agotamiento (null si no ocurre en el horizonte).

POST /api/import, JSON: {"csv":"sku,date,sales_qty,ending_stock_balance\n..."}. Máximo 20.000 filas y 4 MB de cuerpo. La importación devuelve filas insertadas y models_retrained=false.

Errores: 400 dato inválido, 403 origen/host no permitido, 404 ruta inexistente, 413 tamaño excedido, 415 tipo no admitido, 500 fallo inesperado. El despliegue local no ofrece autenticación multiusuario. Nunca utilizarlo como servidor público.

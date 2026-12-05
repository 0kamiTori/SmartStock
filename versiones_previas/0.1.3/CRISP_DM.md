# Desarrollo según CRISP-DM

## 1. Comprensión del negocio
Objetivo confirmado: anticipar ventas y consumo de inventario para apoyar reposición y escenarios de agotamiento. Unidad de decisión: SKU por almacén. Usuario del prototipo: encargado de inventario. El almacén único es un supuesto de las fuentes existentes.
Requisitos: cargar historia válida, consultar stock por fecha, comparar métodos, estimar consumo en plazo, generar sugerencias revisables y conservar evidencia. No se ejecutan órdenes de compra.
Pendiente de acordar con el negocio: tolerancia de error por categoría, costo de faltantes/excedentes, disponibilidad real de entregas pendientes y capacidad de almacenamiento. La fórmula de pedido incluida es una propuesta de implementación y no un óptimo económico demostrado.
Salida: README, alcance vigente y reglas de la aplicación. Cierre del negocio: validación del usuario del objetivo y política de reposición.

## 2. Comprensión de los datos
Fuentes: 1.997 movimientos, catálogo de 12 SKU y parámetros de proveedores. Datos sintéticos, 150 días, del 13/05 al 09/10/2026. Las ventas registradas no identifican demanda perdida. Catálogo y plazos carecen de historial de disponibilidad, por lo que no son predictores de ventas.
Actividad necesaria con datos reales: inventario de fuentes, propietarios y frecuencia; perfil de nulos, duplicados y cambios de unidad; conciliación de movimientos/saldos; confirmar calendario y bodega. La interfaz distingue la fecha del dato de la fecha del sistema.
Salida: diccionario, perfil y registro de supuestos. Cierre: dueño del dato confirma integridad del registro y significado del cero.

## 3. Preparación
Se reutilizan las series existentes y los 1.455 ejemplos completos. Variables: rezagos de 1/7/14/28 días, medias 7/28, desviación 14, frecuencia de venta 28, tiempo sin venta y calendario, más SKU codificado. Solo se usa historia anterior al día objetivo.
Las importaciones son atómicas: CSV con sku,date,sales_qty,ending_stock_balance; fechas consecutivas, cantidades finitas no negativas, claves sin duplicados, sin reescribir el pasado. No se imputa automáticamente un día ausente. Los modelos rechazan SKU desconocidos.
Salida: datos versionados y huellas de historia. Cierre: pruebas de integridad y separación temporal aprobadas; documentar cada transformación.

## 4. Modelado
Se integran los modelos existentes: Ridge alpha10; CART profundidad5/hoja10; bosque80/profundidad7/hoja8/4variables/semilla42. Se mantiene mean28 como referencia. Los pesos activos corresponden al corte 10/08/2026 y no se modifican durante inferencia.
Los pronósticos recursivos incorporan sus propias salidas después del origen. No usan ventas futuras. El promedio de 28 días se fija al origen para los 30 días. La UI ofrece una elección explícita, sin afirmar que un método gane todos los objetivos.
El entrenamiento reproducible queda separado del servidor. Parámetros y resultados se guardan en archivos, con semillas y dependencia NumPy/pandas. Cierre: reproducción, recarga y comparación con referencias sobre la misma muestra.

## 5. Evaluación
Se muestran MAE/RMSE diarios y MAE del consumo en plazo. Tres cortes solapados tienen 1.080 predicciones por método, 720 pares SKU-fecha únicos. Los resultados de la ampliación son retrospectivos. El test original se consumió comparando SBA y mean28; no volver a usarlo para seleccionar los modelos nuevos.
Futuro protocolo: congelar candidato, métricas y tolerancias antes de abrir un período nuevo, suficientemente representativo. Evaluar errores por SKU/categoría, sesgo, faltantes/excedentes bajo una política explícita y costos observados. Comparar la operación con una referencia en piloto. No confundir pruebas del software con evidencia de mejora del negocio.
Salida actual: métricas históricas y pruebas funcionales. Pendiente: evaluación independiente y aceptación empresarial. Cierre: acta de resultados y aprobación de responsables; no se inventa un umbral de aprobación.

## 6. Despliegue y seguimiento
Implementado: servidor local, interfaz web adaptable, SQLite, importación, inferencia y CSV de últimas 100 ejecuciones. Ejecución local sin cuentas ni servicios externos.
Para piloto: servidor HTTPS con autenticación, roles, respaldo/restauración, bitácora de cambios de datos/modelos, límites de uso y protección de información comercial. El servidor estándar incluido sirve para demostración local, no para producción.
Monitorear fechas del último dato, días faltantes, error cuando llegue la venta real, sesgo por SKU y cambios de distribución. Propuesta de cadencia: revisar calidad con cada importación y desempeño semanal; ajustar al volumen real. Reentrenar ante deterioro confirmado, no por calendario sin evidencia. Guardar modelo anterior y poder volver a él.
CRISP-DM es iterativo: un fallo de calidad devuelve a preparación; un error de objetivo devuelve a negocio. El despliegue local no cierra la validación empresarial.

## Referencias
IBM: https://www.ibm.com/docs/en/spss-modeler/18.6.0?topic=projects-crisp-dm-view
Python HTTP server: https://docs.python.org/3/library/http.server.html
Evidencia propia: métricas de los experimentos 01/03 y protocolo de la fase05, con sus limitaciones descritas en el informe consolidado actualizado.

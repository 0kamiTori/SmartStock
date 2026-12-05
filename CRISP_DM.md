# Desarrollo según CRISP-DM

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides*

## 1. Comprensión del negocio
Objetivo confirmado: anticipar ventas y consumo de inventario para apoyar reposición y escenarios de agotamiento. Unidad de decisión: SKU por almacén. Usuario del prototipo: encargado de inventario. El almacén único es un supuesto de las fuentes existentes.
Requisitos: cargar historia válida, consultar stock por fecha, comparar métodos, estimar consumo en plazo, generar sugerencias revisables y conservar evidencia. No se ejecutan órdenes de compra.
Pendiente de acordar con el negocio: tolerancia de error por categoría, costo de faltantes/excedentes, disponibilidad real de entregas pendientes y capacidad de almacenamiento. La fórmula de pedido incluida es una propuesta de implementación y no un óptimo económico demostrado.
Salida: README, alcance vigente y reglas de la aplicación. Cierre del negocio: validación del usuario del objetivo y política de reposición.
Acordado con el usuario (04/12/2026): objetivo de 90 % de tasa de servicio (unidades vendidas / demandadas) **en cada producto**; pedidos al proveedor cada 3 a 5 días; el pedido llega el día del plazo. Sigue sin acordarse el costo de faltantes/excedentes; se sustituye por la curva servicio-inventario (fase 7) y el objetivo de servicio.
Ampliación de alcance (05/12/2026, pedida por el usuario): además de pronóstico y reposición, control de inventario por almacén con auditorías por conteo cíclico sobre almacenes ficticios (versión 0.2.0). No es modelado: no cambia los datos de entrenamiento, los modelos ni su evaluación. Siguen excluidos inspección visual, flotas y conductores.

Informe completo de la fase 1: `docs/entrega/01_CRISP-DM_Fase1_Comprension_del_Negocio` (objetivos, interesados, supuestos, riesgos, criterios de éxito, plan y alcance).

## 2. Comprensión de los datos
Fuentes: 1.997 movimientos, catálogo de 12 SKU y parámetros de proveedores. Datos sintéticos, 150 días, del 13/05 al 09/10/2026. Las ventas registradas no identifican demanda perdida. Catálogo y plazos carecen de historial de disponibilidad, por lo que no son predictores de ventas.
Actividad necesaria con datos reales: inventario de fuentes, propietarios y frecuencia; perfil de nulos, duplicados y cambios de unidad; conciliación de movimientos/saldos; confirmar calendario y bodega. La interfaz distingue la fecha del dato de la fecha del sistema.
Salida: diccionario, perfil y registro de supuestos. Cierre: dueño del dato confirma integridad del registro y significado del cero.

Informe completo de la fase 2: `docs/entrega/02_CRISP-DM_Fase2_Comprension_de_los_Datos` (fuentes, diccionario, perfil por SKU, patrón semanal, demanda intermitente y verificación de calidad, recalculados el 05/12/2026).

## 3. Preparación
Se reutilizan las series existentes y los 1.455 ejemplos completos. Variables: rezagos de 1/7/14/28 días, medias 7/28, desviación 14, frecuencia de venta 28, tiempo sin venta y calendario, más SKU codificado. Solo se usa historia anterior al día objetivo.
Las importaciones son atómicas: CSV con sku,date,sales_qty,ending_stock_balance; fechas consecutivas, cantidades finitas no negativas, claves sin duplicados, sin reescribir el pasado. No se imputa automáticamente un día ausente. Los modelos rechazan SKU desconocidos.
Salida: datos versionados y huellas de historia. Cierre: pruebas de integridad y separación temporal aprobadas; documentar cada transformación.

Informe completo de la fase 3: `docs/entrega/03_CRISP-DM_Fase3_Preparacion_de_los_Datos` (selección, limpieza, variables, de 1.800 filas a 1.455 ejemplos, partición temporal y prevención de fuga).

## 4. Modelado
Se integran los modelos existentes: Ridge alpha10; CART profundidad5/hoja10; bosque80/profundidad7/hoja8/4variables/semilla42. Se mantiene mean28 como referencia. Los pesos activos corresponden al corte 10/08/2026 y no se modifican durante inferencia.
Los pronósticos recursivos incorporan sus propias salidas después del origen. No usan ventas futuras. El promedio de 28 días se fija al origen para los 30 días. La UI ofrece una elección explícita, sin afirmar que un método gane todos los objetivos.
El entrenamiento reproducible queda separado del servidor. Parámetros y resultados se guardan en archivos, con semillas y dependencia NumPy/pandas. Cierre: reproducción, recarga y comparación con referencias sobre la misma muestra.
Reproducción (05/12/2026): `training/reproduccion_2026-12-05/` volvió a ejecutar `entrenar_experimento_03.py` en una carpeta aparte; los modelos del corte 3 son idénticos byte a byte a los activos (mismo SHA-256) y las métricas publicadas coinciden en todos los decimales. Queda cerrada la condición "reproducir entrenamiento" de esta fase; los modelos activos no se modificaron.

## 5. Evaluación
Se muestran MAE/RMSE diarios y MAE del consumo en plazo. Tres cortes solapados tienen 1.080 predicciones por método, 720 pares SKU-fecha únicos. Los resultados de la ampliación son retrospectivos. El test original se consumió comparando SBA y mean28; no volver a usarlo para seleccionar los modelos nuevos.
Futuro protocolo: congelar candidato, métricas y tolerancias antes de abrir un período nuevo, suficientemente representativo. Evaluar errores por SKU/categoría, sesgo, faltantes/excedentes bajo una política explícita y costos observados. Comparar la operación con una referencia en piloto. No confundir pruebas del software con evidencia de mejora del negocio.
Salida actual: métricas históricas y pruebas funcionales. Pendiente: evaluación independiente con datos reales y aceptación empresarial. Cierre: acta de resultados y aprobación de responsables; no se inventa un umbral de aprobación.

Evaluaciones posteriores (04/12/2026), todas con datos **sintéticos** de un generador calibrado solo con datos de diseño (hasta 09/09/2026), protocolo fijado con huella SHA-256 antes de generar datos y semillas distintas en cada fase:
- Fase 6, consumo en plazo: ningún modelo aprendido supera a mean_28 según la regla fijada (mejora >= 5 % con IC95 % < 0). Se mantiene mean_28 para reposición.
- Fase 7, simulación de la fórmula de pedido: el tamaño del stock de seguridad pesa más que el método de pronóstico.
- Fases 8 y 9, con los datos del usuario: con pedidos cada 3 a 5 días, la fórmula actual necesita 1,25 × el stock de seguridad del catálogo para que cada SKU llegue al 90 %; confirmado con semillas nuevas (mínimo 96 %).
- Fase 10, mejoras opcionales: método híbrido (no apto), stock de seguridad por SKU y fórmula plazo + revisión (fallan la confirmación: SKU por debajo de 90 %). Muestra el control del sobreajuste: lo que se elige con unas réplicas se comprueba con otras.
Estas evaluaciones validan el procedimiento, no el desempeño real: el generador es el mismo en todas. Detalle en `INFORME_CAMBIOS.md` y en `training/fase_06` a `fase_10`.

## 6. Despliegue y seguimiento
Implementado: servidor local, interfaz web adaptable, SQLite, importación, inferencia, CSV de últimas 100 ejecuciones y, desde 0.1.3, **seguimiento del error** (`GET /api/tracking` y sección en pantalla) con los días importados después del 09/10/2026. Pedido sugerido con 1,25 × stock de seguridad (0.1.2). Ejecución local sin cuentas ni servicios externos.
Demostración: 55 días sintéticos (10/10 a 03/12/2026) en `data/demo/`, importados en la base local con respaldo previo; error de consumo en plazo en esa demostración: mean_28 13,9 unidades (WAPE 14,6 %), bosque 15,3, Ridge 17,9, árbol 20,7.
Para piloto: servidor HTTPS con autenticación, roles, respaldo/restauración, bitácora de cambios de datos/modelos, límites de uso y protección de información comercial. El servidor estándar incluido sirve para demostración local, no para producción.
Monitorear fechas del último dato, días faltantes, error cuando llegue la venta real (la sección de seguimiento ya lo calcula), sesgo por SKU y cambios de distribución. Propuesta de cadencia: revisar calidad con cada importación y desempeño semanal; ajustar al volumen real. Reentrenar ante deterioro confirmado, no por calendario sin evidencia. Guardar modelo anterior y poder volver a él.
Desde 0.3.0 (05/12/2026): despliegue en Render y Vercel con base Neon, inicio de sesión con roles (consulta, auditor, aprobador), separación de funciones en auditorías, registro de accesos y respaldo/restauración probados con los datos reales de la nube (`docs/evidencias/`). Sigue pendiente: piloto con datos reales, aceptación operativa y costos.
CRISP-DM es iterativo: un fallo de calidad devuelve a preparación; un error de objetivo devuelve a negocio. El despliegue local no cierra la validación empresarial.

## Referencias
IBM: https://www.ibm.com/docs/en/spss-modeler/18.6.0?topic=projects-crisp-dm-view
Python HTTP server: https://docs.python.org/3/library/http.server.html
Evidencia propia: métricas de los experimentos 01/03, protocolo de la fase05 y fases 6 a 10 (`training/`), con sus limitaciones en `INFORME_CAMBIOS.md`.

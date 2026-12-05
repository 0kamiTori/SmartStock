# CRISP-DM · Fase 3: Preparación de los datos

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides · Versión del proyecto 0.3.0 · 05/12/2026*

## 1. Propósito de la fase

Convertir los movimientos de inventario en una **tabla de ejemplos** con la que un modelo pueda aprender. Cada fila es "un producto en un día", con las variables que se conocían **antes** de ese día y la venta que realmente ocurrió. También se definen las particiones de entrenamiento, validación y prueba, y las reglas que impiden la fuga de información.

## 2. Selección de los datos

| Se usa | Para qué |
|---|---|
| Ventas diarias por SKU (`sales_qty`) | Variable objetivo y base de todas las variables |
| Fecha | Variables de calendario y partición temporal |
| Identificador del SKU | Variable categórica |

| Se excluye como predictor | Por qué |
|---|---|
| Stock final del día (`ending_stock_balance`) | Se conoce al cierre del mismo día que se quiere pronosticar: sería fuga de información |
| Costo, mínimo, máximo y punto de reorden | No se sabe desde cuándo están vigentes |
| Plazos históricos y su desviación | Agregados sin fecha de vigencia |
| `user_id` y otros identificadores | No tienen relación causal con la venta |

Estos datos excluidos **sí se usan después**, en la política de pedido (stock, stock de seguridad y plazo), pero no para predecir la venta.

## 3. Limpieza

| Situación | Tratamiento | Filas afectadas |
|---|---|---:|
| Días antes de la primera observación del producto | Se excluyen; no se inventa historia | 9 |
| Días sin movimiento después de la primera observación | Se rellenan con cero ventas (supuesto de registro completo, explícito) | 298 |
| Valores atípicos (picos de venta) | **Se conservan**: son ventas registradas; no se recorta por rango intercuartílico | — |
| Días sin stock | No hay en la historia base. En los datos importados, el seguimiento excluye esas ventanas | 0 |

## 4. Construcción de variables

Para pronosticar el día *t* solo se usan datos hasta el día *t − 1*:

| Variable | Definición |
|---|---|
| `target_day_of_week` | Día de la semana del día pronosticado (lunes 0 a domingo 6) |
| `target_month` | Mes del día pronosticado |
| `target_is_weekend` | 1 si es sábado o domingo |
| `sales_lag_1`, `_7`, `_14`, `_28` | Venta de hace 1, 7, 14 y 28 días |
| `sales_mean_7`, `sales_mean_28` | Promedio de los 7 y 28 días anteriores |
| `sales_std_14` | Desviación estándar de los 14 días anteriores |
| `sales_nonzero_rate_28` | Proporción de días con venta en los 28 anteriores (mide la intermitencia) |
| `days_since_last_sale` | Días desde la última venta positiva |
| `sku` | Producto, codificado en 12 columnas indicadoras (*one-hot*) |

**Total: 12 variables numéricas + 12 indicadores de SKU = 24 columnas de entrada.** Las variables responden a los hallazgos de la fase 2:
- los rezagos de 7, 14 y 28 días y el calendario capturan el patrón semanal;
- la proporción de días con venta y los días desde la última venta describen la demanda intermitente;
- los promedios y la desviación resumen el nivel y la variabilidad recientes.

**Requisito de historia:** para construir una fila hacen falta 28 días anteriores consecutivos y al menos una venta previa. Por eso se descartan las primeras **336 filas** (28 días × 12 productos) como período de calentamiento.

## 5. Resultado: de 1.800 filas a 1.455 ejemplos

| Paso | Filas |
|---|---:|
| Rejilla diaria (12 SKU × 150 días) | 1.800 |
| − días sin historia (antes de la primera observación) | − 9 |
| − calentamiento de 28 días | − 336 |
| **Ejemplos completos** | **1.455** |

## 6. Partición temporal

En un pronóstico **no se mezclan los días al azar**: el modelo debe aprender con el pasado y probarse con el futuro, igual que en la vida real.

| Partición | Fechas | Ejemplos | Uso |
|---|---|---:|---|
| Entrenamiento | 13/05 a 10/08/2026 | 735 | Ajustar los modelos |
| Validación | 11/08 a 09/09/2026 | 360 | Comparar los modelos |
| Prueba (test original) | 10/09 a 09/10/2026 | 360 | Usada **una sola vez** (promedio de 28 días frente a SBA); no se reutiliza para elegir modelos |

**Cortes para el pronóstico a 30 días** (evaluación de origen fijo):

| Corte | Entrena hasta | Pronostica |
|---:|---|---|
| 1 | 11/07/2026 | 12/07 a 10/08 |
| 2 | 26/07/2026 | 27/07 a 25/08 |
| 3 | 10/08/2026 | 11/08 a 09/09 |

Todos los productos comparten las mismas fechas de corte. Los modelos activos de la app son los del **corte 3**.

## 7. Prevención de la fuga de información

| Regla | Cómo se cumple |
|---|---|
| Ninguna variable usa el día pronosticado ni días posteriores | Ventanas de rezago y promedios terminan en *t − 1* |
| Los parámetros de escalado y las categorías se ajustan solo con el entrenamiento | `config_modelado.json` y los JSON de los modelos |
| En el pronóstico a 30 días, después del origen se usan **predicciones**, nunca ventas reales | Pronóstico recursivo en `core.py` y en el entrenamiento |
| El test original no se usa para elegir modelos | Protocolo de la fase 5 sellado con SHA-256 |
| La app calcula las variables igual que el entrenamiento | `tests_consistencia.py`: 1.095 filas con diferencia menor que 10⁻⁶ |

## 8. Preparación en la aplicación (datos nuevos)

La misma lógica rige cuando la app recibe datos nuevos (`POST /api/import`):
- formato CSV `sku,date,sales_qty,ending_stock_balance`;
- fechas consecutivas desde el último día de cada producto, sin duplicados y sin reescribir el pasado;
- cantidades finitas y no negativas; solo SKU conocidos;
- **todo o nada**: si una fila falla, no se guarda ninguna y el mensaje indica la línea;
- no se rellenan huecos en silencio: un día faltante se rechaza.

## 9. Artefactos de la fase

| Artefacto | Ubicación |
|---|---|
| Serie diaria preparada | `training/datos_preparados/serie_diaria_sku.csv` (y copia en `data/`) |
| Ejemplos de entrenamiento y validación | `training/datos_preparados/train.csv` (735), `validation.csv` (360) |
| Configuración de variables y exclusiones | `training/datos_preparados/config_modelado.json` |
| Cortes de evaluación | `training/datos_preparados/cortes_backtesting.csv` |
| Parámetros de catálogo y proveedores | `training/datos_preparados/catalogo_parametros.csv`, `proveedores_parametros.csv` |
| Prueba de paridad de variables | `tests_consistencia.py` |

## 10. Limitaciones

- El relleno con cero supone que todo movimiento quedó registrado.
- Con 150 días, la variable del mes casi no varía: no se puede aprender una estacionalidad anual.
- Un SKU nuevo no tiene indicador ni historia: hay que ampliar el catálogo y reentrenar.
- La venta registrada no corrige la demanda perdida (venta censurada) si en el futuro hay días sin stock.

# CRISP-DM · Fase 4: Modelado

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides · Versión del proyecto 0.3.0 · 05/12/2026*

## 1. Propósito y alcance

Esta fase construye y ajusta los modelos que estiman las **ventas registradas diarias** de cada producto (SKU) y, a partir de ellas, el **consumo durante el plazo de reposición**, que es lo que usa la sugerencia de pedido de la aplicación.

El alcance vigente es predicción de ventas, consumo y apoyo a la reposición. No incluye escaneo exterior, inspección visual, flotas ni seguimiento de conductores.

**Importante:** todos los datos son **sintéticos**. Los resultados describen el comportamiento de los modelos en ese entorno, no el desempeño en una empresa real.

## 2. Datos de entrada al modelado

- **Fuente:** serie diaria de 12 SKU, del 13/05/2026 al 09/10/2026 (150 días), construida en la fase 3 a partir de 1.997 movimientos.
- **Unidad de análisis:** un producto en un día. La etiqueta (*target*) es la venta registrada de ese día.
- **Ejemplos completos:** 1.455. Se exigieron 28 días de historia previa; se excluyeron 345 filas, 9 por días desconocidos y 336 por falta de ventana histórica.

**Separación cronológica.** Se ordena en el tiempo para no aprender con el futuro.

| Partición | Período | Ejemplos | Uso |
|---|---|---:|---|
| Entrenamiento | 13/05 – 10/08/2026 | 735 | Ajustar los modelos |
| Validación | 11/08 – 09/09/2026 | 360 | Comparar y elegir |
| Prueba (test) | 10/09 – 09/10/2026 | 360 | Ya consumida en el experimento original (SBA frente a promedio de 28 días); **no se reutiliza** para elegir los modelos nuevos |

### 2.1 Variables (24 columnas de entrada)

Todas se calculan solo con días **anteriores** al día pronosticado.

| Grupo | Variables |
|---|---|
| Rezagos | Venta de hace 1, 7, 14 y 28 días (`sales_lag_1`, `sales_lag_7`, `sales_lag_14`, `sales_lag_28`) |
| Medias y dispersión | Media de 7 y de 28 días; desviación estándar de 14 días |
| Intermitencia | Proporción de días con venta en 28 días; días desde la última venta |
| Calendario | Día de la semana, mes, fin de semana |
| Producto | Identificador del SKU codificado (*one-hot*: una columna 0/1 por producto) |

Son 12 variables numéricas más 12 columnas del SKU.

## 3. Técnicas de modelado seleccionadas

| Modelo | Tipo | Configuración fijada antes de entrenar | Por qué se incluye |
|---|---|---|---|
| **Promedio de 28 días (mean_28)** | Referencia | Promedio de las últimas 4 semanas, fijo para todo el horizonte | Referencia simple y robusta; obligatoria para saber si un modelo aporta algo |
| **Ridge** | Regresión lineal con penalización L2 | α = 10; variables escaladas con datos de entrenamiento; salidas negativas se llevan a 0 | Candidato original de aprendizaje automático; interpretable |
| **Árbol de regresión (CART)** | Reglas de partición | Profundidad máxima 5; mínimo 10 ejemplos por hoja | Capta relaciones no lineales; no requiere escalar |
| **Bosque aleatorio** | Ensamble de árboles | 80 árboles, profundidad 7, 8 ejemplos por hoja, 4 variables al azar por división, muestreo *bootstrap*, semilla 42 (42 + k para el árbol k) | Reduce la varianza del árbol único |

**Antecedentes del experimento original**, conservados sin recalcular el test: promedio de 7 días, referencia semanal, Croston y SBA (variante corregida de Croston para demanda intermitente).

**Implementación.** Árbol y bosque se implementaron en **NumPy**, sin scikit-learn, y todos los modelos se guardan como **JSON** en `models/`. Se comprobaron dos casos de control: una separación conocida y un caso sin divisiones posibles.

## 4. Diseño de la prueba de los modelos

Se usan dos protocolos de pronóstico, porque responden preguntas distintas:

1. **Diario a un paso (*one-step*):** cada día puede usar las ventas reales hasta el día anterior. Mide la calidad del modelo día a día.
2. **Origen fijo recursivo (30 días):** desde una fecha de corte, el modelo pronostica 30 días seguidos. Después del corte, los rezagos usan las **propias predicciones**, nunca ventas futuras reales. Es lo que hace la aplicación.

**Métricas:**
- **MAE** (error absoluto medio, en unidades) y **RMSE** (raíz del error cuadrático medio, que pesa más los errores grandes) de la venta diaria.
- **MAE del consumo en plazo:** suma de las ventas durante el plazo nominal de cada proveedor (3 a 15 días), comparada con lo real.

**Estabilidad:** tres cortes retrospectivos (11/07, 26/07 y 10/08/2026), con 1.080 predicciones por método. Los cortes se solapan, así que contienen 720 pares SKU-fecha únicos.

## 5. Construcción de los modelos

- **Sin búsqueda de hiperparámetros:** los parámetros se fijaron antes de entrenar, para no ajustar a la validación.
- **Entrenamiento:** con los 735 ejemplos (`training/entrenar_experimento_03.py`).
- **Reproducibilidad:**
  - Semillas fijas y modelos guardados en JSON con su huella SHA-256.
  - `data/prediction_checks.json` guarda predicciones de control que las pruebas verifican con 8 decimales.
- **Paridad entre entrenamiento y aplicación:** `tests_consistencia.py` comprueba tres cosas.
  - Las variables calculadas por la app coinciden con las de la preparación en 1.095 filas (diferencia < 10⁻⁶).
  - Las métricas publicadas se reproducen con 9 decimales.
  - El pronóstico recursivo de la app es idéntico al del entrenamiento.

## 6. Evaluación técnica de los modelos

**Validación diaria (11/08 – 09/09/2026, 360 ejemplos):**

| Método | MAE diario | RMSE diario | MAE consumo en plazo |
|---|---:|---:|---:|
| Promedio 28 días | 5,226 | 7,666 | **11,255** |
| Ridge | 4,913 | **7,061** | 12,418 |
| Árbol de regresión | 5,342 | 7,720 | 19,479 |
| Bosque aleatorio | **4,870** | 7,146 | 14,513 |

**Tres cortes (1.080 predicciones por método):** MAE diario agregado de 4,695 para el bosque, 4,735 para Ridge, 5,035 para el promedio de 28 días y 5,358 para el árbol.

**Lectura.**
- Para la **venta diaria**, el bosque aleatorio y Ridge reducen el error frente al promedio de 28 días (alrededor de 6–7 %).
- Para el **consumo durante el plazo**, que es lo que importa al reponer, el **promedio de 28 días** tiene el menor error. Los modelos recursivos acumulan su propio error al usar sus predicciones como entrada.
- El árbol único es el más inestable en el plazo.

## 7. Decisiones de la fase

1. Los cuatro métodos quedan disponibles en la aplicación, para que el usuario los compare.
2. Para la **sugerencia de pedido** se recomienda el promedio de 28 días; la decisión se confirmó en la fase 5 (evaluación en un período nuevo).
3. Ningún modelo se reentrena con el test original ni con datos posteriores sin un protocolo nuevo fijado de antemano.

## 8. Limitaciones

- Datos sintéticos y solo 150 días: no se puede validar estacionalidad anual.
- La etiqueta es la venta registrada: si hubo faltante, la demanda real fue mayor (venta censurada).
- La validación es retrospectiva y los cortes se solapan; no se calcularon intervalos de confianza en esta fase.
- Los plazos de proveedor son nominales, no entregas medidas.

## 9. Artefactos

| Artefacto | Ubicación |
|---|---|
| Datos preparados y particiones | `training/datos_preparados/` |
| Script de entrenamiento | `training/entrenar_experimento_03.py` |
| Modelos | `models/ridge.json`, `models/decision_tree.json`, `models/random_forest.json` |
| Métricas | `data/metrics.json` |
| Pruebas de paridad | `tests_consistencia.py` |
| Reproducción del entrenamiento | `training/reproduccion_2026-12-05/` (`resultado_comparacion.json`) |

## 10. Reproducción del entrenamiento (05/12/2026)

**Qué se hizo.** Se copiaron el script `entrenar_experimento_03.py`, los datos preparados y el protocolo congelado a una carpeta aparte, y se ejecutó el entrenamiento desde cero (unos 8 segundos), sin tocar los modelos activos de `models/`. Después, `comparar_con_activos.py` comparó lo producido con lo que usa la aplicación.

**Resultado medido.**

| Comprobación | Resultado |
|---|---|
| Árbol de regresión (corte 3) | Idéntico byte a byte: mismo SHA-256 que `models/decision_tree.json` |
| Bosque aleatorio (corte 3, 80 árboles) | Idéntico byte a byte: mismo SHA-256 que `models/random_forest.json` |
| MAE y RMSE diarios de validación | Iguales en todos los decimales (bosque 4,8704; Ridge 4,9128; árbol 5,3416; promedio 28 días 5,2260) |
| MAE del consumo en plazo | Iguales (promedio 28 días 11,2550; Ridge 12,4179; bosque 14,5127; árbol 19,4788) |

**Qué significa.** Cualquiera con el repositorio puede volver a entrenar y obtener exactamente los mismos modelos: la semilla, los datos y el procedimiento están fijados. **No es un nuevo resultado de desempeño**: solo demuestra que el resultado publicado es reproducible. No se reentrenó para cambiar modelos.

**Limitación que sigue abierta.** `training/entrenar_primer_modelo.py`, ejecutado completo, todavía necesita `predicciones_validacion_baselines.csv`, que no está en la entrega. El experimento 03, que es el que produce los modelos activos, sí se reproduce completo.

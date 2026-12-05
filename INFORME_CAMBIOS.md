# SmartStock AI — informe de continuidad y cambios

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides*

Base: entrega 0.1.0 (30/11/2026), recibida en `SmartStock_AI_Contexto_Claude.zip`. Alcance: predicción de ventas registradas, consumo y apoyo a la reposición. Sin escaneo exterior, inspección visual, flotas ni conductores.

Convención: **hecho verificado** = lo ejecuté o medí; **antecedente** = lo afirma la documentación recibida y no lo he repetido; **pendiente** = no verificado.

---

## Entrada 0 — 04/12/2026 — Recepción y diagnóstico (sin cambios de código)

**Problema.** Confirmar qué se recibió y el estado real del código antes de proponer cambios (SS-12, punto 1).

**Archivos afectados.** Ninguno del proyecto. Se añade solo este informe. El entorno `.venv/` y las carpetas `__pycache__/` se generaron localmente al ejecutar; no forman parte de la entrega.

**Acciones y resultados medidos.**

| Comprobación | Resultado |
|---|---|
| Integridad contra `INDICE_FUENTES.csv` (SHA-256 y bytes) | 36/36 coinciden |
| Integridad contra `MANIFEST_SHA256.csv` original | 35/35 coinciden |
| Entorno | CPython 3.12.16, numpy 2.3.5, pandas 3.0.1 (versiones fijadas, instaladas sin conflicto) |
| `python tests.py` | 10/10 pruebas superadas (0,87 s) |
| Paridad de variables: `core.features` frente a `train.csv` + `validation.csv` | 1.095 filas; diferencia máxima 4,99e-09 (redondeo de los CSV) |
| Paridad del pronóstico recursivo (app frente a `recursive_forecast` de entrenamiento), origen 10/08/2026, 12 SKU × 30 días | Diferencia 0 en Ridge, árbol y bosque |
| Pesos activos frente a `data/metrics.json` (validación diaria, 360 filas, solo inferencia) | MAE y RMSE coinciden a 10 decimales en los tres modelos |

Interpretación: los JSON de `models/` son los que produjeron las métricas publicadas, y la aplicación construye las variables igual que el entrenamiento. Esto verifica consistencia, no calidad predictiva nueva: no se reentrenó ni se evaluó ningún período nuevo.

**Defectos comprobados (no corregidos aún).**

1. `POST /api/import` con `csv` que no es texto (número o `null`) devuelve **500** en lugar de 400 (`core.py:96`, `AttributeError` no capturado).
2. Fila CSV incompleta devuelve 400 con un mensaje técnico poco útil (`float() argument must be ... NoneType`).
3. `pending_receipts: true` se acepta como 1 unidad (booleano convertido a número).
4. Las rutas **GET** no validan la cabecera Host: `/api/history` responde 200 con `Host: atacante.example`. Las POST sí la validan. Riesgo: lectura del historial vía *DNS rebinding* (una web maliciosa que hace que su dominio apunte a 127.0.0.1).
5. `training/entrenar_primer_modelo.py` necesita `training/predicciones_validacion_baselines.csv`, que **no está en el paquete**: ese script no se puede reproducir tal cual. `entrenar_experimento_03.py` solo importa sus clases y no depende de ese archivo (no ejecutado, por instrucción de no reentrenar).

**Limitaciones.** Datos sintéticos. No revisé la interfaz visualmente ni el contenido de los PDF/PPTX. Las métricas de fase 5 (SBA frente a mean_28) son antecedente: el test original no está en el paquete y no debe reutilizarse para seleccionar modelos.

**Siguiente paso.** Incremento 1: convertir las comprobaciones de paridad en pruebas permanentes y corregir los defectos 1–4, sin tocar pesos, política de reposición ni alcance.

---

## Entrada 1 — 04/12/2026 — Incremento 1 (versión 0.1.1): robustez y pruebas de consistencia (SS-12, punto 2)

**Problema.** Defectos 1–4 de la entrada 0. Además, la coherencia entre entrenamiento e inferencia solo se había comprobado una vez a mano; ninguna prueba automática la protegía ante cambios futuros en `core.py`.

**Archivos afectados.**

| Archivo | Cambio |
|---|---|
| `core.py` | `finite()` rechaza booleanos; `Store.forecast()` exige `sku` y `model` de texto; `Store.import_csv()` exige texto, detecta filas incompletas y antepone `Línea N:` a cada error de fila |
| `app.py` | Nuevo método `host_ok()`; se aplica a GET (antes solo a POST) |
| `tests.py` | 4 pruebas nuevas (10 → 14) |
| `tests_consistencia.py` | Nuevo: 3 pruebas de paridad y reproducción de métricas |
| `API.md`, `CAMBIOS.md`, `README.md`, `VERIFICACION.json` | Documentan el comportamiento nuevo |
| `versiones_previas/0.1.0/` | Copia íntegra de los 7 archivos anteriores modificados |

No cambian: `models/`, `data/`, `training/`, `static/`, la fórmula de pedido ni el alcance.

**Solución.** Validación de tipos en la frontera (la entrada de la API) en lugar de dejar que los errores de Python lleguen como 500. Para la cabecera Host, la misma regla que ya tenían las POST se reutiliza en GET.

**Efecto esperado en el resultado.** Ninguno en los pronósticos, la sugerencia de pedido ni las métricas: los cambios solo afectan a entradas inválidas y peticiones con un Host ajeno. Para un uso normal, la API responde lo mismo que antes.

**Pruebas ejecutadas y resultados medidos.**

| Verificación | Resultado |
|---|---|
| `tests.py` | 14/14 superadas |
| `tests_consistencia.py` | 3/3 superadas (≈2 s) |
| Las 4 pruebas nuevas contra el código 0.1.0 (copia en directorio temporal) | Fallan las 4 y pasan las 10 originales: las pruebas detectan los defectos |
| SHA-256 de los 9 archivos de `models/` y `data/` | Idénticos a los de antes del cambio |
| Sondas repetidas | `csv=5` y `csv=null` → 400; `pending_receipts=true` → 400; fila incompleta → 400 «Línea 2: …»; GET con Host ajeno → 403; paridades y métricas sin cambios |
| La interfaz usa rutas relativas (`fetch(path)`) | Revisado en código: sigue funcionando con 127.0.0.1 y localhost |

**Limitaciones.**
- La comprobación de Host no es autenticación; sigue sin haber usuarios, roles ni HTTPS (SS-12, punto 6).
- Un cliente que acceda por otro nombre de equipo recibirá 403 en GET; antes recibía la página. El servidor solo escucha en 127.0.0.1, por lo que no afecta al uso documentado.
- No revisé la interfaz visualmente en un navegador.
- `MANIFEST_SHA256.csv` sigue describiendo la entrega 0.1.0 y no se regeneró.
- `entrenar_primer_modelo.py` sigue sin poder reproducirse (falta `predicciones_validacion_baselines.csv`); solo queda documentado.
- Estas pruebas verifican coherencia del software, no calidad predictiva nueva: no hay evaluación independiente.

**Siguiente paso.** Redactar el protocolo de evaluación independiente (SS-12, punto 4) antes de recibir datos nuevos, y pedir al usuario los criterios de negocio necesarios para el punto 5.

---

## Entrada 2 — 04/12/2026 — Fase 6: evaluación en un período sintético nuevo (SS-12, punto 4)

**Problema.** El test original ya se había usado (SBA frente a mean_28) y no sirve para elegir entre Ridge, árbol y bosque. Hacía falta un período nuevo, con reglas fijadas antes de verlo. El usuario pidió que fuera sintético y que yo sugiriera una tolerancia de error.

**Archivos afectados (todos nuevos, en `training/fase_06/`).**

| Archivo | Función |
|---|---|
| `protocolo_fase06.json` | Protocolo fijado: escenarios, réplicas, semillas, orígenes, métricas, tolerancias, regla de decisión, limitaciones y huellas SHA-256 de scripts y modelos |
| `protocolo_fase06.sha256` | Huella del protocolo, registrada antes de generar datos (`4b7a441d…`, 2026-12-04T17:19:44Z) |
| `generar_periodo_sintetico.py` | Generador calibrado solo con datos hasta 09/09/2026 |
| `parametros_generador.json`, `periodo_sintetico.csv` | Parámetros y 97.200 filas generadas (3 escenarios × 30 réplicas × 12 SKU × 90 días) |
| `evaluar_fase06.py` | Evaluación; verifica huellas, paridad con la app y reproducibilidad del período |
| `ventanas_plazo.csv`, `resultados_fase06.json` | 21.600 ventanas de consumo en plazo y resumen |

No cambian: la app, los modelos, los datos de `data/`, la política de reposición ni el alcance.

**Solución.**
- Generador de tipo *hurdle*: cada día hay venta con probabilidad p; si la hay, la cantidad sigue una binomial negativa con patrón semanal propio de cada SKU.
- Tres escenarios: E1 estable, E2 crecimiento hasta +25 % y E3 caída del 30 % desde el día 31.
- Cinco orígenes de pronóstico a 30 días cada 14 días, con los modelos activos sin reentrenar.
- Tolerancia propuesta: WAPE de consumo en plazo ≤ 20 % (en validación, mean_28 tuvo 13,3 %) y, por SKU, RMSE ≤ stock de seguridad / 1,645 (aproximadamente un 95 % de ciclos cubiertos con el stock de seguridad actual).
- Regla: un candidato sustituye a mean_28 solo si mejora al menos un 5 % con IC95 % < 0 en E1 y en otro escenario, no empeora más del 10 % en ninguno y cumple la tolerancia en E1.

**Efecto esperado.** Sin efecto en la app. Era decidir, con un período no visto, si algún modelo aprendido es mejor que mean_28 para la reposición.

**Pruebas ejecutadas.** El evaluador comprobó: huellas iguales al protocolo; pronóstico idéntico a `Store.forecast` en 12 SKU × 4 métodos; período sintético regenerado idéntico al guardado. Duración: 32 s.

**Resultados medidos — MAE de consumo en plazo (unidades por ventana; 1.800 ventanas por método y escenario).**

| Método | E1 estable | E2 crecimiento | E3 caída | Cumple tolerancia en E1 |
|---|---:|---:|---:|---|
| mean_28 | **16,05** (WAPE 17,3 %) | **18,91** | **16,70** | Sí |
| Random Forest | 16,68 (+3,9 %; IC95 de la diferencia [0,14; 1,16]) | 19,54 (+3,4 %) | 20,06 (+20,2 %) | Sí |
| Ridge | 19,37 (+20,7 %) | 19,84 (+4,9 %) | 24,05 (+44,0 %) | No (SKU-1007, 1012) |
| Árbol | 23,39 (+45,7 %) | 25,58 (+35,3 %) | 27,26 (+63,3 %) | No (SKU-1007, 1012) |

Error diario a 30 días (E1): Random Forest MAE 5,38 y Ridge RMSE 7,37 frente a mean_28 con 5,59 y 7,82. Se repite el patrón de validación: los modelos aprendidos aciertan mejor el día a día, pero mean_28 acierta mejor el consumo acumulado que guía el pedido.

**Decisión según el protocolo: ningún candidato es apto; se mantiene mean_28 para reposición.** Solo vale para este entorno sintético.

**Diagnóstico exploratorio (posterior, no cambia la decisión).** La desventaja se concentra en los SKU intermitentes 1007 y 1012: sesgo en E1 de +23,5 y +19,7 (bosque), +31,0 y +19,8 (Ridge) y +58,0 y +42,4 (árbol), frente a ≈0 de mean_28. En SKU 1003, 1010 y 1011 el bosque o Ridge igualan o mejoran a mean_28. Hipótesis no comprobada: en la recursión, las predicciones nunca son cero, lo que deja `days_since_last_sale` en 1 y eleva `sales_nonzero_rate_28`.

**Limitaciones.**
- Los datos son sintéticos y el resultado depende del generador. Ventas independientes día a día, sin autocorrelación, favorecen a los métodos que promedian.
- La tolerancia la propuse yo; no está acordada con el negocio.
- En E3, mean_28 tampoco cumple la tolerancia (WAPE 21,5 %): una caída sostenida degrada a todos los métodos.
- Este período ya se usó: si se diseña un método híbrido por tipo de SKU, debe evaluarse con réplicas nuevas (otras semillas) y un protocolo nuevo.

**Siguiente paso.** (a) Simular la política de pedidos y obtener la curva de faltantes frente a inventario (SS-12, punto 5); (b) opcionalmente, protocolo 6b para probar un método híbrido (mean_28 en intermitentes y bosque en continuos) con semillas nuevas.

---

## Entrada 3 — 04/12/2026 — Fase 7: simulación de la política de reposición (SS-12, punto 5)

**Problema.** No se conoce el costo de quedarse sin producto, así que no se puede calcular una política «óptima». Lo que sí se puede es mostrar el compromiso entre nivel de servicio e inventario para distintos tamaños del stock de seguridad, y que el responsable elija.

**Archivos afectados (nuevos, en `training/fase_07/`).** `protocolo_fase07.json` (fijado antes de simular; huella `d7e6c3ec…` registrada a las 2026-12-04T20:00:48Z en `protocolo_fase07.sha256`), `simular_politica.py`, `simulacion_por_sku.csv` (14.400 filas), `curva_servicio_inventario.csv` y `resumen_fase07.json`. Sin cambios en la app, los modelos, los datos ni la política.

**Solución.** Se simula día a día la fórmula de la app, `pedido = max(0, techo(consumo_en_plazo + k·SS − stock − pendientes))`:
- k ∈ {0; 0,5; 1; 1,5; 2}; la política actual corresponde a k = 1;
- 4 métodos de pronóstico, 3 escenarios, 20 réplicas nuevas (semillas 7000+);
- ventas perdidas y registro solo de lo vendido;
- stock inicial real del 09/10; pedido que llega al inicio del día t+L+1;
- se miden los días 16 a 90.

**Efecto esperado.** Ninguno en la app. Aporta información para decidir el tamaño del stock de seguridad.

**Pruebas.** Huellas de scripts, `core.py` y modelos iguales a las del protocolo. El primer pedido simulado coincide con `suggested_order` de la app en los 12 SKU × 4 métodos.

**Resultados medidos (escenario estable, media de 20 réplicas; intervalo entre réplicas entre corchetes).**

| k (× stock de seguridad) | Método | Tasa de servicio | Unidades perdidas | Inventario medio (unid.) | Valor del inventario |
|---:|---|---:|---:|---:|---:|
| 0 | mean_28 | 55,5 % | 5.958 | 128 | 0,5 M |
| 0,5 | mean_28 | 98,3 % [97,1–99,2] | 225 | 430 | 1,6 M |
| **1 (actual)** | mean_28 | 99,8 % [99,3–100] | 22 | 937 | 3,3 M |
| 1,5 | mean_28 | 100,0 % | 1 | 1.464 | 5,1 M |
| 0,5 | Random Forest | 98,4 % | 212 | 437 | 1,7 M |
| 0,5 | Ridge | 99,0 % | 131 | 541 | 2,1 M |

Lectura:
1. **El tamaño del stock de seguridad pesa mucho más que el método de pronóstico.** En el escenario estable, pasar de k = 0,5 a k = 1 duplica el inventario (430 → 937 unidades; 1,6 → 3,3 M) para ganar 1,5 puntos de servicio (98,3 → 99,8 %).
2. **Con k = 0,5 se alcanza un 98 % de servicio** en los escenarios estable y de caída. En el de crecimiento hace falta k = 1 para el 98 % (con k = 0,5 se llega a un 96,3 %).
3. **Entre métodos, a igual k, las diferencias son pequeñas.** Ridge logra algo más de servicio porque sobrestima y acumula más inventario, lo que equivale a tener un stock de seguridad mayor, no a pronosticar mejor. Random Forest y mean_28 quedan prácticamente empatados (98,4 % frente a 98,3 % con k = 0,5); el bosque emite unos 56 pedidos más.
4. Superar `max_stock` solo ocurre con k ≥ 1,5 o con el árbol.

**Limitaciones.**
- Demanda sintética: el resultado depende del generador.
- El momento de llegada del pedido (día L+1) es un supuesto propio. La fórmula de la app cubre L días, así que queda un día sin cubrir por ciclo; esto penaliza sobre todo los valores bajos de k. Con llegada en el día L, los valores de k necesarios serían probablemente menores (no medido).
- La revisión diaria produce un pedido casi diario por SKU (≈700 pedidos en 900 SKU-días), algo poco realista. No hay lotes mínimos ni calendario de entregas.
- La rejilla de k es gruesa: el k que da exactamente un 98 % puede estar entre 0,5 y 1.
- No se calcula costo de mantener: el catálogo no indica a qué período corresponde.

**Siguiente paso.** (a) Que el responsable del inventario elija un nivel de servicio objetivo; (b) análisis de sensibilidad con protocolo nuevo: llegada en el día L, rejilla fina de k (0,5–1,0) y revisión semanal; (c) solo después, y con aprobación explícita, valorar cambiar el k por defecto de la app conservando la versión anterior.

## Entrada 4 — 04/12/2026 — Fase 8: sensibilidad con llegada en el día L y objetivo de 90 %

**Problema.** La fase 7 suponía que el pedido llegaba un día después del plazo (L+1) y usaba una rejilla gruesa de k. El usuario confirmó dos datos (04/12/2026): **el objetivo de servicio es 90 %** y **el pedido llega el día del plazo** (si el proveedor tarda 7 días, llega el día 7).

**Archivos afectados (nuevos, la app no cambia).**
- `training/fase_08/simular_sensibilidad.py`: reutiliza sin cambios el pronóstico y la fórmula de la fase 7; cambia solo la llegada (t+L), la rejilla de k y la frecuencia de revisión.
- `training/fase_08/protocolo_fase08.json` y `protocolo_fase08.sha256` (`dd16424e…`): fijados antes de generar la demanda y antes de simular.
- Resultados: `simulacion_por_sku.csv` (28.800 filas), `curva_servicio_inventario.csv`, `servicio_por_sku.csv`, `resumen_fase08.json`.

**Solución.** Simulación diaria con demanda sintética nueva (semillas 8000+, 3 escenarios × 20 réplicas), métodos mean_28 (el vigente para reposición) y Random Forest, k ∈ {0; 0,1; 0,2; 0,3; 0,4; 0,5; 0,75; 1; 1,5; 2}, revisión diaria o semanal. La regla de lectura se fijó antes: menor k cuya *tasa de servicio* (unidades vendidas / unidades demandadas, sumando los 12 productos) llega al 90 % en los tres escenarios, en media y en el percentil 2,5 % entre réplicas.

**Efecto esperado.** Ninguno en la app. Da una referencia para decidir el stock de seguridad.

**Pruebas ejecutadas.** Huellas del protocolo comprobadas al arrancar; paridad de la fórmula con la sugerencia de la app (k = 1) en los 12 SKU y 4 métodos; huellas SHA-256 de los 9 archivos de `models/` y `data/` sin cambios; `core.py` sin cambios (`fc918e99…`). Duración: 88 s.

**Resultados medidos (mean_28, revisión diaria, media de 20 réplicas; percentil 2,5 % entre corchetes).**

| k | Estable | Crecimiento | Caída | Valor del inventario (estable) |
|---:|---:|---:|---:|---:|
| 0 | 80,1 % | 73,9 % | 88,4 % | 0,62 M |
| 0,1 | 91,1 % | 86,7 % | 95,5 % | 0,83 M |
| **0,2** | **96,1 % [94,5]** | **93,6 % [92,4]** | **98,4 % [97,5]** | **1,10 M** |
| 0,3 | 98,1 % | 96,8 % | 99,3 % | 1,41 M |
| 0,5 | 99,4 % | 99,0 % | 99,8 % | 2,07 M |
| 1 (actual) | 100 % | 99,9 % | 100 % | 3,83 M |

Revisión semanal con la misma fórmula: k = 1 da 86,0 % / 79,5 % / 93,7 %; hace falta k = 1,5 (96,8 % / 93,3 % / 99,1 %; 3,96 M) para el 90 %. Los pedidos bajan de ≈700 a ≈112 en el período medido.

Lectura:
1. **Con el plazo corregido, el 90 % se alcanza con k = 0,2 en revisión diaria**, en los tres escenarios y también en el percentil 2,5 % (regla fijada). El inventario es ≈29 % del que exige k = 1 (1,10 M frente a 3,83 M en el escenario estable).
2. **El supuesto de llegada pesaba mucho:** con k = 0 el servicio sube de 55,5 % (fase 7, L+1) a 80,1 %. Confirma la limitación anotada en la entrada 3.
3. **Random Forest necesita el mismo k que mean_28** (0,2) para el objetivo agregado, con algo más de inventario (1,19 M frente a 1,10 M en el estable). No hay motivo para cambiar de método.
4. **La fórmula actual no sirve tal cual para revisión semanal:** solo cubre el plazo, no los 7 días hasta la siguiente revisión, y por eso necesita un k mucho mayor.
5. **Advertencia importante (lectura descriptiva, no estaba en la regla fijada):** el 90 % agregado esconde productos por debajo. Con k = 0,2 los SKU 1005, 1006, 1007 y 1012 quedan entre 79 % y 94 % según el escenario, y el 1008 baja a 89 % en el de crecimiento. Para que **cada uno** de los 12 SKU llegue al 90 % en los tres escenarios, mean_28 necesita k = 0,75 y Random Forest k = 0,4. La ventaja del bosque aquí viene probablemente de su sobrestimación en SKU intermitentes (fase 6), no de un mejor pronóstico. Como este criterio se miró después de ver los datos, no sirve para elegir método.

**Limitaciones.**
- Demanda sintética: el resultado depende del generador.
- Sin lotes mínimos ni calendario de entregas; la revisión diaria implica casi un pedido diario por SKU.
- No se modela la variabilidad del plazo (el proveedor siempre cumple).
- No se ha decidido si el 90 % es agregado o por producto; cambia mucho el k (0,2 frente a 0,75 con mean_28).

**Siguiente paso.** (a) Que el usuario defina si el 90 % se exige por producto o en conjunto; (b) con esa decisión y aprobación explícita, proponer el cambio del k por defecto de la app (o un k por SKU), conservando la versión anterior en `versiones_previas/` y con pruebas; (c) si la operación real es semanal, diseñar una variante de la fórmula que cubra plazo + ciclo de revisión, con protocolo nuevo.

## Entrada 5 — 04/12/2026 — Fase 9 y versión 0.1.2: stock de seguridad × 1,25

**Problema.** El usuario fijó tres datos: **90 % de servicio en cada producto**, **pedidos cada 3 a 5 días** y llegada el día del plazo. También **aprobó cambiar el stock de seguridad por defecto de la app**. La fase 8 suponía pedidos diarios, así que su k (0,2 o 0,75) no servía: la fórmula de la app cubre solo los días del plazo, no los días hasta el pedido siguiente.

**Archivos afectados.**
- Nuevos: `training/fase_09/simular_revision_3a5.py`, `protocolo_fase09.json` y `.sha256` (`09407e89…`), resultados de selección y de confirmación.
- Modificados: `core.py` (constante `SAFETY_MULTIPLIER = 1.25` y campos nuevos en la respuesta), `static/index.html` (muestra el stock de seguridad aplicado), `tests.py` (+1 prueba), `API.md`, `README.md`, `CAMBIOS.md`, `VERIFICACION.json`.
- Versión anterior completa en `versiones_previas/0.1.1/`.

**Solución.**
1. **Selección:** se simularon pedidos cada 3, 4 y 5 días y con intervalo aleatorio entre 3 y 5, con mean_28, 3 escenarios × 20 réplicas (semillas 9000+) y k de 0 a 3. Se elige el menor k con el que **los 12 SKU** llegan al 90 % en todos los casos.
2. **Confirmación:** se repitió solo ese k con semillas nuevas (9500+).
3. **Aplicación en la app:** como multiplicador global del stock de seguridad del catálogo.

**Resultados medidos.**

| | k | Peor SKU con pedido cada 3 / 4 / 5 días / 3-5 al azar | Valor del inventario (estable) |
|---|---:|---|---:|
| Fórmula actual | 1 (antes) | 97,4 % / 95,7 % / **87,9 %** / 91,8 % | 3,03 M |
| Fórmula actual (selección) | **1,25** | 98,9 % / 98,8 % / 95,7 % / 97,1 % | 3,92 M |
| Fórmula actual (confirmación) | 1,25 | 97,5 % / 97,5 % / 96,0 % / 97,4 % | — |
| Variante plazo + días hasta el pedido siguiente (informativa) | 0,5 | 92,2 % / 92,7 % / 92,7 % / 93,6 % | 3,36 M |

- Con k = 1, los SKU 1008 (89,1 %) y 1011 (87,9 %) no llegaban al 90 % cuando se pide cada 5 días y la demanda crece.
- Con 1,25, la sugerencia de pedido actual (mean_28, origen 09/10/2026) sube de 161 a 311 unidades sumando los 12 SKU.

**Pruebas ejecutadas.**
- `tests.py`: 15/15. `tests_consistencia.py`: 3/3.
- Con multiplicador 1,0, la sugerencia es idéntica a la de 0.1.1 en 48/48 combinaciones (12 SKU × 4 modelos).
- Prueba HTTP de punta a punta sobre una copia temporal: la página muestra el stock de seguridad; `/api/forecast` devuelve los campos nuevos.
- Modelos y datos sin cambios (no se reentrenó).

**Efecto esperado.** Pedidos sugeridos mayores y más inventario (≈ +29 % de valor frente a k = 1 en el escenario estable), a cambio de que ningún producto baje del 90 % de servicio con pedidos cada 3 a 5 días, según la simulación.

**Limitaciones.**
- Demanda sintética: el 1,25 no está validado con datos reales.
- Un k global sobreprotege a los productos de mucha venta.
- La variante que cubre plazo + días hasta el pedido siguiente lograría el objetivo con ≈14 % menos inventario, pero cambia la fórmula y exige saber cuándo será el próximo pedido. No se implementó: requiere aprobación aparte.
- Las simulaciones de las fases 7 a 9 comprueban la huella de `core.py` 0.1.1; para repetirlas hay que usar `versiones_previas/0.1.1/core.py`.
- `MANIFEST_SHA256.csv` sigue siendo el de 0.1.0.

**Siguiente paso.**
- Revisar la app a mano.
- Cuando haya ventas reales posteriores al 09/10/2026, comprobar el servicio real por producto.
- Decidir si se implementa la variante "plazo + días hasta el pedido siguiente", con un campo nuevo en la pantalla.

## Entrada 6 — 04/12/2026 — Versión 0.1.3: datos de demostración y seguimiento del error

**Problema.**
- El usuario observó que los modelos daban siempre el mismo resultado. **No es un fallo:** el pronóstico es determinista (pesos fijos, sin azar) y la base no tenía días posteriores al 09/10/2026. Se comprobó que los cuatro métodos cambian al importar un día nuevo.
- No hay ventas reales nuevas y el trabajo es de muestra para la sustentación. El usuario pidió datos sintéticos para la predicción.
- Faltaba además una forma de medir el error con datos nuevos.

**Archivos afectados.**
- Nuevos:
  - `training/demo/generar_datos_demo.py`
  - `data/demo/ventas_sinteticas_2026-10-10_a_2026-12-03.csv` (660 filas)
  - `data/demo/detalle_simulacion_demo.csv`
- Modificados:
  - `core.py`: nuevas funciones `predict_path` y `tracking`.
  - `app.py`: nueva ruta `GET /api/tracking`.
  - `static/index.html`: nueva sección "Seguimiento del pronóstico" y aviso de datos sintéticos.
  - `tests.py`: +1 prueba y la ruta nueva en la prueba de cabecera Host.
  - Documentación: `API.md`, `README.md`, `CAMBIOS.md`, `VERIFICACION.json`.
- Respaldos:
  - Versión anterior del código en `versiones_previas/0.1.2/`.
  - Base local anterior en `versiones_previas/runtime_antes_demo/inventario.sqlite3` (1.791 días, 35 escenarios).

**Solución.**
1. **Datos:** demanda generada con el generador de la fase 6 (escenario estable, semilla 11000, distinta de todas las anteriores). Las existencias se simulan con la política vigente:
   - mean_28 con 1,25 × stock de seguridad;
   - pedidos cada 3 a 5 días;
   - llegada el día del plazo;
   - ventas perdidas si se agota el stock.

   Resultado: servicio simulado de 99,9 % (mínimo 98,5 %, SKU-1002).
2. **Seguimiento:** cada 7 días desde el 09/10/2026, cada método pronostica con la historia hasta esa fecha de corte y se compara su consumo en plazo con lo vendido. Las ventanas con algún día sin stock se excluyen, porque la venta registrada subestima la demanda.
3. **Importación** de los 55 días en la base local, tras respaldarla.

**Efecto esperado.**
- Los pronósticos de la app parten ahora del 03/12/2026, así que cambian respecto a los anteriores.
- La pantalla muestra el error de cada método con datos posteriores al test.
- Sin cambios en modelos, pesos, política ni alcance.

**Pruebas ejecutadas.**
- `tests.py`: 16/16. `tests_consistencia.py`: 3/3.
- Pronóstico de 30 días idéntico a 0.1.2 en 48/48 combinaciones.
- Prueba sin fuga: la ventana de corte 09/10 coincide con el pronóstico hecho antes de importar las ventas futuras (9 decimales).
- Prueba HTTP de punta a punta (importar, seguimiento y pronóstico) sobre una copia temporal.

**Resultados medidos (demostración sintética, 85 ventanas válidas por método, 3 excluidas por agotamiento).**

| Método | MAE en plazo (unidades) | WAPE | Sesgo |
|---|---:|---:|---:|
| Promedio 28 días | 13,87 | 14,6 % | −2,3 % |
| Bosque aleatorio | 15,27 | 16,1 % | −0,3 % |
| Ridge | 17,87 | 18,8 % | +9,8 % |
| Árbol | 20,69 | 21,8 % | +3,4 % |

El orden coincide con la fase 6 (mean_28 por delante y el bosque cerca), algo esperable porque se usa el mismo generador.

**Limitaciones.**
- **Los datos son sintéticos y salen del mismo generador usado para elegir el método y el k.** Esta tabla no es una prueba independiente ni evidencia empresarial; sirve para mostrar el procedimiento en la sustentación.
- Las existencias reflejan la política simulada, no un almacén real.
- Ventanas solapadas: la cifra de ventanas no equivale a muestras independientes.

**Siguiente paso.**
- Preparar el guion de la demostración.
- Cuando haya ventas reales, importarlas tras restaurar la base o en una base aparte, y usar la misma sección de seguimiento como evaluación real.

## Entrada 7 — 04/12/2026 — Fase 10: mejoras opcionales evaluadas (ninguna entra en la app)

**Problema.** El usuario pidió realizar las tres mejoras opcionales:
- método híbrido;
- fórmula que cubre plazo + días hasta el siguiente pedido;
- stock de seguridad por SKU.

Cada una debía entrar en la app solo si cumplía una regla fijada de antemano.

**Archivos afectados.**
- Nuevos:
  - `training/fase_10/evaluar_mejoras.py`
  - `protocolo_fase10.json` y `.sha256` (`0d14d69f…`), fijados antes de generar datos
  - `ventanas_hibrido.csv`, `resultado_hibrido.json`
  - `servicio_por_sku_{seleccion,confirmacion}.csv`, `resultado_{seleccion,confirmacion}.json`
- La app no cambia.

**Solución.**
- **Parte A (híbrido):**
  - Qué es: mean_28 en los SKU intermitentes y Random Forest en el resto. Un SKU es intermitente si su ADI (días entre días con venta) > 1,32 en los datos de diseño hasta 09/09/2026. Resultado: SKU-1006, 1007 y 1012.
  - Datos: 3 escenarios × 30 réplicas (semillas 12200+), 5 orígenes, consumo en plazo.
  - Regla: la misma de la fase 6.
- **Parte B (políticas):** cuatro configuraciones con mean_28 (A o B, k global o por SKU), pedidos cada 3, 4, 5 o 3-5 días, 3 escenarios × 20 réplicas.
  - Selección con semillas 12000+.
  - Confirmación con semillas 12500+.
  - Se adopta lo que deja los 12 SKU ≥ 90 % en la confirmación. El k por SKU solo se adopta si ahorra ≥ 5 % de inventario.

**Resultados medidos.**

Parte A, frente a mean_28:

| Escenario | MAE mean_28 | MAE híbrido | Mejora | IC95 % de la diferencia |
|---|---:|---:|---:|---|
| Estable | 16,34 | 16,15 | +1,2 % | [−0,43; +0,03] (no significativa) |
| Crecimiento | 18,01 | 18,49 | −2,7 % | [+0,26; +0,71] (peor) |
| Caída | 16,73 | 17,48 | −4,5 % | [+0,51; +0,99] (peor) |

Decisión: **no apto**.

Parte B, confirmación:

| Configuración | k elegido en selección | Peor SKU | SKU < 90 % | Valor de inventario medio |
|---|---|---:|---|---:|
| A global (la de la app) | 1,25 | 95,3 % | ninguno | 3,95 M |
| A por SKU | 0,75–1,25 | 87,9 % | 1001, 1007, 1012 | 2,84 M |
| B global | 0,5 | 87,8 % | 1007 | 3,36 M |
| B por SKU | 0–0,5 | 87,8 % | 1007 | 2,36 M |

Decisión según la regla:
- Política A: se mantiene el **k global 1,25**.
- Política B: **ninguna** configuración pasa, así que no se implementa.

**Lectura.**
- Los ajustes finos (k por SKU, fórmula B con k bajo) parecían ahorrar entre 15 % y 40 % de inventario en la selección. Con datos nuevos dejan productos por debajo del 90 %: el ahorro venía en parte de ajustarse a las réplicas de selección (sobreajuste).
- La etapa de confirmación existe precisamente para detectar esto.
- El 1,25 global se confirma por segunda vez (95,3 % mínimo, semillas distintas de la fase 9).

**Pruebas ejecutadas.** Huellas del protocolo comprobadas en las tres ejecuciones; 5.400 ventanas en la parte A, con el híbrido distinto de mean_28 solo en los 9 SKU no intermitentes. No se modificó código de la app.

**Limitaciones.**
- Datos sintéticos del mismo generador.
- La fórmula B podría pasar con un k algo mayor (p. ej. 0,75), pero probarlo ahora sería ajustar después de ver resultados. Exigiría un protocolo nuevo con otras semillas.

**Siguiente paso.** Ninguno técnico obligatorio. Para la sustentación, presentar esta fase como ejemplo de control del sobreajuste.

## Entrada 8 — 04/12/2026 — Versión 0.1.4: revisión visual, materiales de sustentación y orden del entregable

**Problema.**
- Faltaban por hacer tres cosas: la revisión visual de la pantalla, los materiales de sustentación (que describían la versión 0.1.0) y el orden del entregable (manifiesto de 0.1.0 y entrenamiento original no reproducible).
- En la pantalla, el historial no explicaba por qué el mismo producto y método daba pedidos distintos.

**Archivos afectados.**
- Código:
  - `static/index.html`: columnas de recepciones pendientes y stock de seguridad, nota explicativa y errores con un decimal.
  - `app.py`: `/favicon.ico` responde 204.
- Documentación:
  - `CRISP_DM.md`, `README.md`, `CAMBIOS.md`, `VERIFICACION.json`, `MANIFEST_SHA256.csv`.
  - Nuevos: `docs/GUION_SUSTENTACION.md` y `docs/SmartStock_AI_Modelado_Inventario_v0.1.4.pptx`.
- Versión anterior en `versiones_previas/0.1.3/`. `app.py` e `index.html` se reconstruyeron deshaciendo exactamente las ediciones, porque no se copiaron antes de editar; se comprobó que las sustituciones inversas coinciden una a una.

**Solución y pruebas.**
- **Revisión visual** con Chrome DevTools sobre una copia de la base, en el puerto 8799, para no tocar el historial del usuario. Se revisaron pantalla completa a 1280 px y vista móvil a 390 px; no hay desbordamiento horizontal. Pronóstico, seguimiento e historial funcionaron. Único error de consola: un 404 de favicon, ya corregido.
- **Pruebas:** `tests.py` 16/16 y `tests_consistencia.py` 3/3 tras los cambios.
- **Presentación:** se duplicaron diapositivas existentes para conservar el diseño:
  - 5 diapositivas nuevas: fase 6, curva servicio-inventario, el 1,25, mejoras descartadas y seguimiento;
  - portada, tabla CRISP-DM y conclusiones actualizadas;
  - notas del orador con las fuentes.

  `validate.py` (estructura, relaciones y esquemas) pasa. **No se pudo hacer revisión visual de la presentación:** en el equipo no hay LibreOffice ni PowerPoint para convertirla en imágenes. Se estimó el ajuste del texto por caja (ancho, alto y tamaño de letra) y se acortaron 4 textos con riesgo de desborde.

**Efecto esperado.** Materiales coherentes con el estado actual. La pantalla explica las diferencias entre escenarios. Sin cambios en modelos, pesos, política ni alcance.

**Limitaciones.**
- La presentación v0.1.4 debe abrirse en PowerPoint antes de la sustentación para revisar a ojo las diapositivas 19 a 24.
- Los PDF de `docs/` siguen siendo los de 0.1.0.

**Siguiente paso.** Revisar la presentación en PowerPoint y ensayar con el guion.

## Entrada 9 — 05/12/2026 — Versión 0.1.5: despliegue en Render y Vercel con base de datos en Neon

**Problema.** El usuario pidió publicar la app en Vercel y Render y, si hacía falta, usar Neon. La app solo aceptaba peticiones del equipo local (127.0.0.1) y guardaba los datos en SQLite. En Vercel eso no sirve: las funciones son temporales, el disco solo se puede escribir en `/tmp` y cada instancia tendría su propia base, así que el historial se perdería. Neon (PostgreSQL gestionado) resuelve la persistencia en ambas plataformas.

**Archivos afectados.**
- `core.py`: adaptador mínimo `_PgConn` que traduce el SQL de SQLite a PostgreSQL (marcadores `?`, tipos, bloqueo de importación, id insertado). Se activa solo si existe `DATABASE_URL`. Un bloqueo consultivo evita sembrar dos veces si arrancan dos instancias a la vez. Con `SMARTSTOCK_SEED_DEMO=1` la base nueva recibe también los 55 días sintéticos.
- `app.py`: la lógica de rutas pasa a una función común `handle()`. La usan el servidor local (Render) y el objeto WSGI `app` (Vercel). La comprobación del dominio (cabecera Host) y del origen admite además los dominios públicos que publican Render y Vercel o que se declaren en `ALLOWED_HOSTS`. Con `SMARTSTOCK_ALLOW_IMPORT=0` la URL pública no permite importar.
- Nuevos: `render.yaml`, `vercel.json`, `.vercelignore`, `.gitignore`, `.python-version` y `DESPLIEGUE.md`. `requirements.txt` añade `psycopg[binary]==3.3.9`.
- Versión anterior en `versiones_previas/0.1.4/`.

**Efecto esperado.** Sin variables de entorno, la app se comporta exactamente como la 0.1.4. Sin cambios en modelos, pesos, política de reposición ni alcance.

**Pruebas ejecutadas.**
- `tests.py` 16/16 y `tests_consistencia.py` 3/3, en modo SQLite.
- PostgreSQL 16 real en local (paquete `pgserver`):
  - siembra 2.451 filas hasta el 03/12/2026, y un segundo arranque no vuelve a sembrar;
  - los pronósticos de los 4 métodos y el seguimiento son idénticos a SQLite;
  - el rechazo de importación es atómico y la importación válida funciona.
- WSGI: el dominio permitido responde 200 y un dominio ajeno 403; un POST con origen ajeno da 403; la importación desactivada da 403.
- Simulación de Render (`HOST=0.0.0.0`, `PORT`, `RENDER_EXTERNAL_HOSTNAME`): mismas respuestas.

**Limitaciones.**
- No se ha desplegado todavía: requiere las cuentas del usuario en GitHub, Render, Vercel y Neon.
- No se probó contra Neon real ni en la plataforma Vercel; la compatibilidad con su pooler se cuidó desactivando las sentencias preparadas.
- La URL pública no tiene autenticación.

**Siguiente paso.** Seguir `DESPLIEGUE.md`, comprobar ambas URL y anotarlas en el guion de sustentación.

## Entrada 10 — 05/12/2026 — Versión 0.1.6: dominio principal de Vercel y verificación en la nube

**Problema.** En Vercel, el dominio principal del proyecto (`smart-stock-teto14.vercel.app`) respondía 403 «Host no permitido». Vercel no lo publica en `VERCEL_URL`, `VERCEL_BRANCH_URL` ni `VERCEL_PROJECT_PRODUCTION_URL`; el alias de rama sí funcionaba.

**Archivos afectados.** `app.py`: con `VERCEL=1` se acepta el dominio de la petición, porque Vercel solo entrega a la función los dominios asignados al proyecto. Los POST siguen exigiendo que el origen sea el mismo dominio. Fuera de Vercel no cambia nada. La versión 0.1.5 queda en el historial de git.

**Pruebas ejecutadas.**
- `tests.py` 16/16 y `tests_consistencia.py` 3/3.
- Con `VERCEL=1`: dominio principal aceptado; origen del mismo dominio aceptado; origen ajeno rechazado. Sin `VERCEL`: el mismo dominio se rechaza, como antes.
- **Render** (`https://smartstock-ai-tvbw.onrender.com`), con la base en Neon:
  - 12 productos, último dato 03/12/2026;
  - el pronóstico funciona;
  - seguimiento: mean_28 13,9, Ridge 17,9, árbol 20,7, bosque 15,3;
  - importación bloqueada (403) y origen ajeno rechazado (403).
  - La prueba dejó una ejecución (n.º 1) en el historial compartido.

**Limitaciones.** Vercel se verifica tras este despliegue. La URL pública no tiene autenticación.

**Siguiente paso.** Comprobar la URL de Vercel y que el historial se comparte con Render.

## Entrada 11 — 05/12/2026 — Versión 0.2.0: almacenes ficticios y auditoría de inventario

**Problema.** El usuario pidió que la app no solo pronostique, sino que permita **auditar almacenes ficticios con sus productos alojados en la aplicación**, con otras funciones útiles, y que quede funcionando en Vercel y Render. Los documentos de contexto (RAG, guía CRISP-DM, informes, pitch, presentaciones) no describen esta función: el RAG solo menciona la "auditoría inmutable" como trabajo futuro y el almacén único como supuesto. El diseño sigue prácticas estándar de control de inventario.

**Cambio de alcance (explicado y aprobado por pedido explícito).** Antes: predicción de ventas, consumo y apoyo a la reposición. Ahora, además: control de inventario por almacén y auditoría. Siguen excluidos inspección visual, flotas y conductores. Versión anterior conservada en la etiqueta git `v0.1.6` y en `versiones_previas/0.1.6/`.

**Archivos afectados.**
- Nuevos: `almacenes.py` (lógica), `data/almacenes.json` (3 almacenes ficticios, reglas ABC y frecuencias), `tests_almacenes.py`.
- `core.py`: crea el módulo al iniciar; adaptador PostgreSQL generalizado.
- `app.py`: rutas `/api/warehouses`, `/api/reconciliation`, `/api/audits` (crear, ver, contar, simular, cerrar, anular, exportar, verificar) y `/api/movements`.
- `static/index.html`: pestaña "Almacenes y auditoría".
- Documentación: `README.md`, `API.md`, `CAMBIOS.md`, `CRISP_DM.md`, `VERIFICACION.json`.

**Solución.**
- *Inventario por ubicación:* el último saldo de cada SKU se reparte 50 % / 30 % / 20 % entre los almacenes; en el principal, 70 % en picking y 30 % en reserva. Al sembrar cuadra exactamente con el histórico.
- *ABC:* Pareto por valor consumido en 90 días (80 % / 95 %). *Frecuencia de conteo:* A 30, B 90, C 180 días; es un supuesto editable, no un criterio acordado con una empresa.
- *Auditoría:* fotografía de cantidades del sistema; conteo a ciegas opcional; tolerancia; conteo manual o simulado (sintético y reproducible, marcado como tal). Al cerrar: IRA (líneas dentro de tolerancia), exactitud en valor, faltantes y sobrantes, por clase ABC y mayores diferencias.
- *Ajustes:* solo con responsable que aprueba; cambian el inventario por ubicación y quedan en el kárdex. **No** cambian el histórico de ventas ni los pronósticos.
- *Integridad:* huella SHA-256 de cada auditoría cerrada encadenada con la anterior; la verificación detecta alteraciones posteriores al cierre.

**Efecto esperado.** La app cubre también el control físico del inventario en almacenes de demostración. Los pronósticos y la reposición no cambian.

**Pruebas ejecutadas.**
- `tests.py` 16/16, `tests_consistencia.py` 3/3 y `tests_almacenes.py` 14/14 (siembra, ABC, conteo a ciegas, una auditoría abierta por almacén, validaciones, IRA y valor, tolerancia, ajustes sin tocar el histórico ni el pronóstico, simulación reproducible, cadena de huellas y detección de alteraciones, anulación, filtros de alcance, rutas HTTP con Host/Origin, 404 y CSV).
- PostgreSQL 16 real en local: resumen, conciliación, auditorías, IRA, ajustes y cadena idénticos a SQLite; alteración detectada.
- Interfaz en Chrome (copia de la base, puerto 8799): crear auditoría a ciegas, simular, cerrar con ajustes, kárdex y verificación; sin errores de consola; sin desborde a 390 px.

**Limitaciones.**
- Almacenes, conteos simulados y ABC salen de datos sintéticos: demuestran el procedimiento, no exactitud real de un almacén.
- Sin autenticación: el auditor y el aprobador son nombres declarados. La cadena de huellas detecta alteraciones, pero quien controle la base podría recalcularla entera; para garantía fuerte haría falta firmar o publicar la última huella fuera de la base.
- Una importación nueva de ventas no mueve el inventario por ubicación; la conciliación lo muestra.
- Los informes de `docs/entrega` (Cascada fases 3 a 5) describen la 0.1.4: no incluyen este módulo.

**Siguiente paso.** Verificar Render y Vercel con la 0.2.0; actualizar los informes de entrega si el módulo debe sustentarse.

## Entrada 12 — 05/12/2026 — Versión 0.3.0: inicio de sesión y roles, respaldo probado y reproducción del entrenamiento

**Problema.** El RAG (SS-12, punto 6) pide autenticación, roles, respaldo y restauración probados antes de publicar el servidor, y la app ya era pública: cualquiera podía crear y cerrar auditorías con un nombre inventado. Además, la fase de Modelado (SS-03) seguía abierta en "reproducir entrenamiento". El usuario pidió hacer los puntos 5, 6 y 7 y luego actualizar los documentos y el guion.

**Archivos afectados.**
- Nuevos: `auth.py`, `respaldo.py`, `tests_seguridad.py`, `training/reproduccion_2026-12-05/` (copia de entradas, salidas, `comparar_con_activos.py`, `resultado_comparacion.json`) y `docs/evidencias/prueba_restauracion_2026-12-05.json`.
- Modificados: `app.py`, `core.py`, `almacenes.py`, `static/index.html`, `tests.py` y `tests_almacenes.py` (inician sesión), `vercel.json`, `README.md`, `API.md`, `DESPLIEGUE.md`, `CRISP_DM.md`, `CAMBIOS.md`, `VERIFICACION.json`.
- Versión anterior: etiqueta `v0.2.0` y `versiones_previas/0.2.0/`.

**Solución.**
- *Punto 5, acceso:* contraseñas PBKDF2-HMAC-SHA256 (240.000 iteraciones, sal por usuario); sesión con token aleatorio en cookie HttpOnly, SameSite=Strict y Secure en HTTPS, guardada como SHA-256 en la base y válida 8 horas; bloqueo de 5 minutos tras 5 fallos; roles jerárquicos consulta < auditor < aprobador; registro de accesos. En auditorías, el auditor y el aprobador salen de la sesión y quedan dentro de la huella; quien crea una auditoría no puede cerrarla (separación de funciones).
- *Punto 6, respaldo:* exportación JSON con SHA-256 por tabla; verificación; restauración solo en bases vacías, con ajuste de los contadores de id en PostgreSQL. Descarga desde la app sin usuarios; por consola, opcionalmente con usuarios.
- *Punto 7, reproducción:* se ejecutó el entrenamiento en una carpeta aparte, sin tocar `models/`.
- *En la nube:* tablas nuevas y columna `created_by` aplicadas en Neon; creadas 4 cuentas (jurado/consulta, auditor, aprobador, supervisor/aprobador) con contraseñas aleatorias que no se guardan en el repositorio.

**Efecto esperado.** Solo usuarios con cuenta acceden. Cada acción queda atribuida a una persona real. La base se puede respaldar y restaurar. El entrenamiento es reproducible. Pronósticos, modelos y política de reposición no cambian.

**Pruebas ejecutadas y resultados medidos.**
- `tests.py` 16/16, `tests_consistencia.py` 3/3, `tests_almacenes.py` 14/14 y `tests_seguridad.py` 10/10:
  - contraseña nunca en claro y sal distinta por usuario;
  - inicio de sesión correcto y fallido;
  - bloqueo y desbloqueo; caducidad y cierre de sesión;
  - roles; cambio de contraseña que cierra sesiones;
  - separación de funciones; registro de accesos;
  - respaldo y restauración idénticos, sin sobrescribir y con detección de alteraciones;
  - HTTP con 401/403, cookies y respaldo por rol.
- **Defecto hallado por las pruebas y corregido:** al lanzar el error de credenciales dentro de la transacción, esta se deshacía; los intentos fallidos no se contaban y el bloqueo no funcionaba. Ahora el error se lanza tras confirmar.
- PostgreSQL 16 local: bloqueo, separación de funciones y restauración PG→PG y PG→SQLite idénticos; los id siguen tras restaurar.
- **Restauración con los datos reales de Neon** (2.451 días, 48 ubicaciones, 1 auditoría, 4 usuarios) en PostgreSQL y SQLite vacíos: tablas idénticas por SHA-256, cadena de auditorías íntegra, productos y seguimiento idénticos (11,7 s).
- **Reproducción del entrenamiento:** árbol y bosque del corte 3 idénticos byte a byte (mismo SHA-256) a `models/`; Ridge igual al modelo previo; MAE y RMSE diarios y MAE en plazo iguales en todos los decimales (por ejemplo, bosque 4,8704 y mean_28 en plazo 11,2550).
- Interfaz en Chrome, copia local: acceso fallido y correcto; consulta sin controles de auditoría; auditor crea y cuenta pero no cierra; aprobador cierra con ajustes; verificación; usuarios y accesos. Se corrigió que la barra de usuario seguía visible tras cerrar sesión.

**Limitaciones.**
- No hay recuperación de contraseña por correo: la restablece quien administra con `auth.py clave`.
- No hay doble factor.
- El servidor no limita la tasa de peticiones por dirección IP: solo bloquea por cuenta.
- Las contraseñas iniciales se entregaron por el chat: conviene cambiarlas tras la sustentación.
- La cadena de huellas detecta alteraciones, pero no impide que quien controle la base la recalcule entera.

**Siguiente paso.** Publicar la 0.3.0, verificar el acceso en Render y Vercel, y actualizar los informes de entrega, el guion y el ZIP.

## Entrada 13 — 05/12/2026 — Documentación 0.3.0, guion para tres integrantes y material de sustentación

**Problema.** Los informes de entrega (01–06) y el guion describían la versión 0.1.4: una app local, sin nube, sin auditorías y sin acceso por roles. El usuario pidió:
- actualizar los documentos y el guion;
- un guion repartido entre los tres integrantes;
- agregar sus nombres a la documentación;
- dos ZIP, uno con la documentación (CRISP-DM y cascada, con la parte visual) y otro con el material de sustentación (qué exponer, preguntas probables y qué estudiar).

**Archivos afectados.**
- Reescritos: `docs/entrega/03` a `06` (.md y .docx) y `docs/GUION_SUSTENTACION.md`.
- Ampliados: `docs/entrega/01` (sección 10, reproducción) y `02` (reproducibilidad y decisión).
- Nuevos:
  - `docs/sustentacion/S1_Que_exponer`, `S2_Preguntas_probables_del_profesor` y `S3_Que_estudiar` (.md y .docx);
  - `docs/sustentacion/GUION_SUSTENTACION.docx`;
  - `docs/capturas/` (7 capturas).
- Línea de integrantes añadida en `CRISP_DM.md`, `INFORME_CAMBIOS.md`, `CAMBIOS.md`, `DESPLIEGUE.md` y `API.md`.
- Versión anterior de los informes y el guion: etiqueta `v0.2.0`.

**Solución.**
- Los informes reflejan:
  - el despliegue en Render, Vercel y Neon;
  - el módulo de almacenes;
  - el acceso con roles y el respaldo probado;
  - la reproducción del entrenamiento;
  - las 43 pruebas.
- El informe 04 incluye las capturas de la interfaz. El guion reparte 15 minutos en tres bloques: Julian (negocio, datos y metodología), John (modelado y evaluación) y Juan David (aplicación con demostración).
- Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides. Se mantuvo la grafía "Paredes" que ya usaban el README y la interfaz.

**Efecto esperado.** La documentación coincide con lo que está desplegado. No cambia el código, los modelos, los pesos, la política de reposición ni el alcance.

**Pruebas ejecutadas y resultados medidos.**
- Los 10 .docx se abren con python-docx: contienen los tres nombres y la versión 0.3.0, sin marcas Markdown sueltas, y el informe 04 tiene sus 7 imágenes.
- Se exportaron a PDF con Word y se revisaron visualmente el informe 04 y el guion: se corrigió un ">" suelto en las citas.
- Todas las cifras del guion y de las preguntas salen de los informes, de `data/metrics.json` y de las evidencias.

**Limitaciones.**
- La presentación `docs/SmartStock_AI_Modelado_Inventario_v0.1.4.pptx` no se actualizó: sigue describiendo la 0.1.4.
- Las contraseñas de la nube no figuran en ningún documento: se entregaron por el chat.

**Siguiente paso.** Ensayar el guion con la app en la nube; cambiar las contraseñas y la clave de Neon después de la sustentación.

## Entrada 14 — 05/12/2026 — Presentación actualizada a 0.3.0

**Problema.** La presentación (`docs/SmartStock_AI_Modelado_Inventario_v0.1.4.pptx`) describía la app local 0.1.4, sin almacenes, acceso por roles, nube ni reproducción, y no nombraba a los integrantes.

**Archivos afectados.**
- Nuevo: `docs/SmartStock_AI_Presentacion_v0.3.0.pptx`. La versión 0.1.4 se conserva sin cambios.
- Modificados: `docs/GUION_SUSTENTACION.md` (reparto de diapositivas) y `docs/sustentacion/S1_Que_exponer.md`.

**Solución.**
- Portada con los tres integrantes y la versión 0.3.0.
- Tabla CRISP-DM con el estado actual.
- Cinco diapositivas nuevas: auditoría de almacenes, acceso por roles, comprobaciones (43 pruebas, modelos idénticos, restauración de Neon), despliegue en la nube y capturas de la app.
- Conclusiones actualizadas y numeración rehecha.
- Notas con "Presenta: …" en cada diapositiva.
- En la diapositiva 22, la tabla pisaba el texto (venía de la 0.1.4): se ajustaron el ancho de las columnas y la letra.

**Efecto esperado.** La presentación coincide con la app publicada y con el guion. No cambia código, modelos ni cifras.

**Pruebas ejecutadas y resultados medidos.**
- El validador de paquetes OOXML pasó.
- Las 29 diapositivas se exportaron con PowerPoint y se revisaron visualmente. Se corrigieron los desbordes de texto de las diapositivas 22, 24, 26, 27 y 29.

**Limitaciones.** Las cifras de las diapositivas 2 a 22 no se recalcularon: son las mismas de la 0.1.4, que no cambiaron.

## Entrada 15 — 05/12/2026 — Informes de las fases 1, 2 y 3 de CRISP-DM

**Problema.** La entrega solo tenía informes de las fases 4 a 6 de CRISP-DM. Las fases 1 a 3 estaban resumidas en unas pocas líneas de `CRISP_DM.md`.

**Archivos afectados.**
- Nuevos, en `docs/entrega/` (.md y .docx):
  - `01_CRISP-DM_Fase1_Comprension_del_Negocio`
  - `02_CRISP-DM_Fase2_Comprension_de_los_Datos`
  - `03_CRISP-DM_Fase3_Preparacion_de_los_Datos`
- Renombrados para mantener el orden de las fases (su contenido no cambia):
  - 01→04 (Modelado), 02→05 (Evaluación), 03→06 (Despliegue);
  - 04→07, 05→08 y 06→09 (Cascada).
- Actualizados:
  - `CRISP_DM.md`: enlaza los tres informes nuevos.
  - `README.md`: tabla de informes.
  - `docs/sustentacion/S1_Que_exponer` y `S3_Que_estudiar`: números de informe.

**Solución.**
- **Fase 1:** problema y pregunta de negocio, objetivos, interesados, recursos, supuestos (con los acordados el 04/12/2026), restricciones, riesgos y mitigaciones, criterios de éxito técnicos, plan y alcance.
- **Fase 2:** fuentes, diccionario de columnas, catálogo de productos, perfil de ventas por SKU, patrón semanal, demanda intermitente y verificación de calidad.
- **Fase 3:** selección y exclusión de variables, limpieza, construcción de las 24 columnas de entrada, el paso de 1.800 filas a 1.455 ejemplos, partición temporal, cortes, prevención de fuga, reglas de importación y artefactos.

**Efecto esperado.** Las seis fases de CRISP-DM quedan documentadas con el mismo formato. No cambia el código, los modelos, los pesos, la política de reposición ni el alcance.

**Pruebas ejecutadas y resultados medidos.**
- Las cifras de la fase 2 se recalcularon el 05/12/2026 sobre `training/datos_preparados/serie_diaria_sku.csv`, `data/catalogo_parametros.csv` y `data/lead_times.json`:
  - 1.800 filas y 1.997 transacciones;
  - 0 duplicados y 0 negativos;
  - 63 celdas nulas, todas en 9 días sin historia;
  - 298 días rellenados con cero;
  - stock mínimo de 29 unidades;
  - días sin venta: 58 %, 74 % y 79 % en SKU-1006, SKU-1007 y SKU-1012;
  - venta media por SKU de 20,16 unidades el sábado y 11,63 el martes.
- Particiones verificadas: 735 ejemplos de entrenamiento y 360 de validación, en `train.csv` y `validation.csv`.
- Los tres Word se exportaron a PDF (6, 5 y 5 páginas) y se revisaron visualmente.

**Limitaciones.**
- Son datos sintéticos.
- El perfil describe la historia preparada, no fuentes reales.
- Las notas de las diapositivas 24 y 25 de la presentación todavía citan los números de informe anteriores (04 y 05, ahora 07 y 08): el archivo estaba abierto en PowerPoint y no se pudo guardar.

**Siguiente paso.** Con datos reales, repetir el perfil de la fase 2 y confirmar con el dueño del dato el significado de un día sin registros.

## Entrada 16 — 05/12/2026 — Presentación reestructurada para la sustentación

**Problema.** La presentación 0.3.0 tenía poco texto explicativo: los títulos y las tablas no alcanzaban para apoyarse al hablar. Algunas diapositivas estaban cargadas de tablas, y las de apoyo estaban mezcladas con las de exposición.

**Archivos afectados.**
- Nuevos:
  - `docs/SmartStock_AI_Presentacion_Sustentacion.pptx`
  - `docs/presentacion_build.js` (el generador, con pptxgenjs)
- Actualizados: `docs/GUION_SUSTENTACION.md` y `docs/sustentacion/S1_Que_exponer.md` (con sus .docx).
- `docs/SmartStock_AI_Presentacion_v0.3.0.pptx` se conserva sin cambios.

**Solución.**
- **Cinco secciones con agenda:** problema y método, negocio y datos, modelos y evaluación, la aplicación, y conclusiones.
- **Texto de apoyo en cada diapositiva:**
  - una frase explicativa de una o dos líneas debajo del título;
  - un solo elemento visual principal: gráfico, cifras destacadas, tarjetas o diagrama;
  - una nota de una línea con la advertencia o la idea clave.
- **Contenido nuevo:**
  - las fases 1 a 3 con los datos del perfil (patrón semanal y demanda intermitente);
  - el resultado central en una sola diapositiva, con el error diario y el error en el plazo lado a lado;
  - la fórmula del pedido completa;
  - el flujo de auditoría;
  - el diagrama de la nube;
  - una diapositiva de límites y siguiente paso.
- **Anexo para preguntas:** las diapositivas de apoyo pasan a un anexo (configuración de modelos, tres cortes, test original, ocho métodos y agotamiento) y se agrega un glosario.
- **Diseño:**
  - letra mínima de 13 puntos; títulos de 28 y frases explicativas de 16;
  - los colores de la versión anterior;
  - gráficos nativos de PowerPoint, que se pueden editar.
- **Notas del orador:** dicen quién presenta, qué decir y la fuente de cada cifra.

**Efecto esperado.** Los integrantes pueden apoyarse en el texto de cada diapositiva sin saturar al público. No cambia el código, los modelos, las cifras, la política de reposición ni el alcance.

**Pruebas ejecutadas y resultados medidos.**
- El validador de paquetes OOXML pasó.
- Las 30 diapositivas se exportaron con PowerPoint y se revisaron visualmente. Se corrigieron:
  - los títulos, que salían centrados;
  - tablas con espacio sobrante;
  - una palabra que se cortaba en un encabezado;
  - una etiqueta que dejaba el "%" en una línea sola.
- Las cifras salen de la presentación 0.3.0 y del perfil de datos recalculado hoy, salvo dos que vienen de los informes de la fase 1: los 3 a 5 días entre pedidos y la llegada el día del plazo.

**Limitaciones.**
- El tiempo de cada bloque debe ensayarse en voz alta: son 24 diapositivas para 15 minutos más la demostración.
- Ya con PowerPoint cerrado, se corrigieron las notas de las diapositivas 24 y 25 de la presentación anterior: ahora citan los informes 07 y 08. Así queda resuelta la limitación de la entrada 15.

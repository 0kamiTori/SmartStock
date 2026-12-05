# CRISP-DM · Fase 5: Evaluación

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides · Versión del proyecto 0.3.0 · 05/12/2026*

## 1. Propósito

Esta fase comprueba si los modelos y la política de pedido cumplen el **objetivo de negocio**, revisa la calidad del proceso seguido y decide los próximos pasos.

## 2. Criterios de negocio

Acordados con el usuario el 04/12/2026:

| Criterio | Valor |
|---|---|
| Nivel de servicio objetivo | 90 % de **tasa de servicio** (unidades vendidas / unidades demandadas) **en cada producto** |
| Frecuencia de pedido al proveedor | Cada 3 a 5 días |
| Llegada del pedido | El día en que vence el plazo del proveedor |

No hay un costo de faltante acordado. En su lugar se usa la curva servicio–inventario y el objetivo de servicio.

**Regla de método:** un modelo aprendido sustituye al promedio de 28 días solo si cumple todas estas condiciones:
- reduce el MAE del consumo en plazo al menos 5 %, con intervalo de confianza del 95 % por debajo de 0, en el escenario estable y en otro escenario;
- no empeora más de 10 % en ningún escenario;
- cumple WAPE ≤ 20 %.

## 3. Método de evaluación

- **Datos:** sintéticos nuevos, de un generador calibrado **solo con datos de diseño** (hasta el 09/09/2026), con tres escenarios: estable, crecimiento (+25 %) y caída (−30 % desde el día 31).
- **Protocolo:** fijado y sellado con una huella **SHA-256** antes de generar datos o evaluar. Las semillas son distintas en cada fase.
- **Selección y confirmación separadas:** lo que se elige con unas réplicas se comprueba con otras nuevas.
- **Simulación de la política:** día a día, con la fórmula de la app, ventas perdidas e historia censurada.

## 4. Resultados

### 4.1 Test original (antecedente, ya consumido)

Período del 10/09 al 09/10/2026, consumo en plazo. El promedio de 28 días tuvo MAE 18,99 y SBA 21,67: **SBA tuvo 14,13 % más error**, y el promedio ganó en 10 de 12 SKU. Este test no se reutiliza para elegir los modelos nuevos.

### 4.2 Fase 6: período sintético nuevo (90 días, 3 escenarios × 30 réplicas)

MAE del consumo en plazo:

| Método | Estable | Crecimiento | Caída |
|---|---:|---:|---:|
| **Promedio 28 días** | **16,05** | **18,91** | **16,70** |
| Bosque aleatorio | 16,68 | 19,54 | 20,06 |
| Ridge | 19,37 | 19,84 | 24,05 |
| Árbol | 23,39 | 25,58 | 27,26 |

**Decisión:** ningún modelo aprendido cumple la regla. Se mantiene el promedio de 28 días para la reposición.

### 4.3 Fase 7: compromiso entre servicio e inventario

Escenario estable, promedio de 28 días, multiplicador k del stock de seguridad (supuesto inicial de llegada en el día L+1):

| Stock de seguridad | Tasa de servicio | Valor del inventario |
|---|---:|---:|
| Sin stock de seguridad (k = 0) | 55,5 % | 0,5 M |
| k = 0,5 | 98,3 % | 1,6 M |
| k = 1 | 99,8 % | 3,3 M |
| k = 1,5 | 100 % | 5,1 M |

**Lectura:** el tamaño del stock de seguridad pesa más que el método de pronóstico. A igual k, los métodos casi empatan.

### 4.4 Fases 8 y 9: política con los datos acordados

- **Fase 8:** con la llegada corregida al día L y revisión diaria, bastaba k = 0,2 para el 90 % agregado. Pero, para que **cada** producto llegue al 90 %, hacía falta k = 0,75.
- **Fase 9:** con pedidos cada 3, 4 o 5 días, o a intervalos aleatorios de 3 a 5, la fórmula actual necesita **k = 1,25**.

| Multiplicador | Peor producto (selección) | Peor producto (confirmación) | Valor del inventario (estable) |
|---|---:|---:|---:|
| 1,00 | 87,9 % (no cumple) | — | 3,03 M |
| **1,25** | **95,7 %** | **96,0 %** | 3,92 M |

**Decisión:** se aplica k = 1,25 en la aplicación (versión 0.1.2), con aprobación del usuario y conservando la versión anterior.

### 4.5 Fase 10: mejoras opcionales (ninguna adoptada)

| Mejora | Lo que prometía en la selección | Resultado con datos nuevos | Decisión |
|---|---|---|---|
| Método híbrido (promedio en SKU intermitentes, bosque en el resto) | Menor error | +1,2 % en estable, sin significancia; −2,7 % en crecimiento y −4,5 % en caída | No apto |
| Stock de seguridad por producto | −28 % de inventario | 3 productos bajo 90 % (mín. 87,9 %) | No se adopta |
| Fórmula plazo + días hasta el próximo pedido | −15 % a −40 % de inventario | SKU-1007 al 87,8 % | No se adopta |

El multiplicador global 1,25 se confirmó por segunda vez, con un mínimo de 95,3 % por producto.

### 4.6 Demostración con seguimiento del error

Con 55 días sintéticos posteriores al 09/10/2026, la aplicación midió el error de cada método cada 7 días (85 ventanas válidas por método):

| Método | MAE en plazo | WAPE | Sesgo |
|---|---:|---:|---:|
| Promedio 28 días | 13,9 | 14,6 % | −2,3 % |
| Bosque aleatorio | 15,3 | 16,1 % | −0,3 % |
| Ridge | 17,9 | 18,8 % | +9,8 % |
| Árbol | 20,7 | 21,8 % | +3,4 % |

## 5. Revisión del proceso

**Lo que se hizo bien:**
- Protocolos sellados antes de ver datos.
- El test consumido no se reutilizó.
- Hubo etapa de confirmación.
- Las pruebas de paridad garantizan que la app usa los mismos cálculos que el entrenamiento.

**Problemas detectados y corregidos:**
- El supuesto propio de llegada en L+1 penalizaba los stocks de seguridad bajos. Se corrigió con el dato del usuario en la fase 8.
- La fase 10 mostró que los ajustes finos estaban sobreajustados a las réplicas de selección. La confirmación lo detectó.

**Reproducibilidad (actualizado el 05/12/2026):** el entrenamiento de los modelos activos (experimento 03) se volvió a ejecutar en una carpeta aparte y produjo modelos idénticos byte a byte y las mismas métricas (ver informe de la fase 4, sección 10). Sigue abierto un detalle menor: `training/entrenar_primer_modelo.py` completo necesita `predicciones_validacion_baselines.csv`, que no está en la entrega.

## 6. Decisión y próximos pasos

- **Decisión:** desplegar como **aplicación de demostración académica** (local y en la nube: Render y Vercel con base Neon, desde 0.1.5), con el promedio de 28 días para reponer y el stock de seguridad × 1,25. Los modelos y la política no cambiaron en las versiones 0.2.0 (almacenes y auditorías) ni 0.3.0 (acceso con roles y respaldo). **No apto para producción** sin validación con datos reales.
- **Próximos pasos:**
  1. Importar ventas reales y usar el seguimiento como evaluación independiente.
  2. Reentrenar con protocolo tras 8 a 12 semanas de datos reales.
  3. Acordar costos de faltante y de mantener inventario.

## 7. Limitaciones

- Todas las evaluaciones usan el **mismo generador sintético**: validan el procedimiento, no el desempeño real.
- Las réplicas de una misma fase comparten supuestos (nivel estable por SKU, patrón semanal fijo).
- No se mide beneficio económico.

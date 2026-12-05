# Guion de sustentación — SmartStock AI (versión 0.1.4)

Duración sugerida: 12–15 minutos de exposición + preguntas. Todo lo que se muestra corre en el equipo local.

## 0. Preparación (antes de entrar)

1. Abrir una terminal en `C:\DesarrolloEmpresariales\SmartStock_AI_Inventario` y ejecutar:
   ```
   .venv\Scripts\python tests.py
   .venv\Scripts\python tests_consistencia.py
   .venv\Scripts\python app.py
   ```
   Deben pasar 16 + 3 pruebas. Dejar abierta http://127.0.0.1:8765.
2. Tener a mano `INFORME_CAMBIOS.md` (entradas 0 a 8) y `CRISP_DM.md`.
3. Si la base se ensució con pruebas, se puede volver al estado de demostración: detener la app, borrar `runtime/inventario.sqlite3` (al arrancar, la app la recrea con los datos base hasta el 09/10/2026) e importar desde la pantalla `data/demo/ventas_sinteticas_2026-10-10_a_2026-12-03.csv`.

## 1. Problema y alcance (1–2 min)

**Qué decir.** "SmartStock AI pronostica ventas registradas y consumo de inventario por producto y sugiere cuánto pedir. El encargado de inventario revisa la sugerencia; la app no envía compras." El alcance vigente es predicción de ventas, consumo y apoyo a la reposición: no hay escaneo exterior, inspección visual, flotas ni seguimiento de conductores.

**Aclarar desde el inicio:** los datos son sintéticos. El trabajo demuestra un procedimiento completo y verificable, no un beneficio empresarial medido.

## 2. Metodología CRISP-DM (2 min)

Recorrer las seis fases con una frase cada una (ver `CRISP_DM.md`):
- **Negocio:** objetivo de 90 % de servicio por producto, pedidos cada 3–5 días, llegada el día del plazo (datos acordados).
- **Datos:** 12 productos, 150 días (13/05 a 09/10/2026).
- **Preparación:** rezagos, medias móviles y calendario; solo historia anterior al día pronosticado.
- **Modelado:** referencia de promedio de 28 días, Ridge, árbol de regresión y bosque aleatorio.
- **Evaluación:** protocolo fijado antes de ver datos, con huella SHA-256 (fases 6 a 10).
- **Despliegue:** app local con seguimiento del error.

## 3. Demostración en vivo (5–6 min)

| Paso | Qué hacer en pantalla | Qué decir |
|---|---|---|
| 1 | Mostrar el aviso superior y la lista de productos (stock al 03/12/2026) | "La base llega al 03/12 porque importamos 55 días sintéticos de demostración." |
| 2 | **Pronóstico:** SKU-1010, promedio de 28 días, recepciones 0 → Generar | Leer la línea: consumo en plazo, stock de seguridad 1,25 × catálogo, pedido sugerido. Mostrar las barras de 30 días. |
| 3 | Repetir con **Bosque aleatorio** | "Los métodos aprendidos captan el patrón semanal; el promedio es una línea plana por diseño." |
| 4 | Poner 100 en recepciones pendientes → Generar | "El pedido baja: la fórmula descuenta lo que ya viene en camino." |
| 5 | **Seguimiento → Calcular seguimiento** | "Cada 7 días desde el 09/10 cada método pronosticó con la historia disponible y lo comparamos con lo vendido. El promedio de 28 días tiene el menor error (13,9 unidades, WAPE 14,6 %); el bosque queda cerca (15,3)." Abrir el detalle por producto. |
| 6 | **Historial** | "Cada escenario queda guardado con sus recepciones y su stock de seguridad; se exporta a CSV." |
| 7 | (Opcional) **Resultados de validación** | Métricas históricas del ajuste original (11/08 a 09/09/2026). |

Si algo falla en vivo: el mismo flujo está cubierto por las pruebas automáticas (paso 0).

## 4. Resultados de la evaluación (3 min)

Una idea por fase:
1. **Fase 6.** En un período sintético nuevo, ningún modelo aprendido supera al promedio de 28 días en consumo durante el plazo. Por eso se mantiene para reponer.
2. **Fase 7.** El tamaño del stock de seguridad pesa más que el método de pronóstico.
3. **Fases 8–9.** Con pedidos cada 3–5 días, la fórmula necesita 1,25 × el stock de seguridad del catálogo para que **cada** producto llegue al 90 %. Se confirmó con datos nuevos: mínimo 96 %. Se aplicó en la app con aprobación y se conservó la versión anterior.
4. **Fase 10.** Tres mejoras parecían ahorrar entre 15 % y 40 % de inventario, pero al comprobarlas con datos nuevos dejaron productos por debajo del 90 %. **No se adoptaron.** Ejemplo de control del sobreajuste.

## 5. Limitaciones y trabajo futuro (1–2 min)

- Datos sintéticos, siempre del mismo generador: valida el procedimiento, no el desempeño real.
- Faltan los costos reales de faltante y de mantener inventario.
- Un único 1,25 para todos los productos sobreprotege a los de mucha venta.
- Futuro:
  - Importar ventas reales y usar la sección de seguimiento como evaluación independiente.
  - Reentrenar con protocolo tras 8–12 semanas de datos reales.
  - Volver a probar la fórmula "plazo + días hasta el próximo pedido" con un protocolo nuevo.
  - Para un piloto: autenticación, HTTPS y respaldos.

## 6. Preguntas probables del jurado y respuestas

**¿Los datos son reales?**
No. La base inicial y los 55 días de demostración son sintéticos. El generador se calibró solo con el período de diseño (hasta 09/09/2026), así que no ve el período de prueba. Lo que se demuestra es el procedimiento; con datos reales se repite tal cual.

**Si el bosque aleatorio tiene menor error diario, ¿por qué se usa el promedio de 28 días para reponer?**
Para reponer importa el consumo acumulado durante el plazo, no el día a día. En esa métrica, el promedio ganó en la validación (11,26 frente a 14,51) y en la fase 6. Los modelos recursivos acumulan su propio error al usar sus predicciones como entrada. La regla de decisión exigía una mejora de al menos 5 % y estadísticamente clara, y ningún modelo la cumplió.

**¿De dónde sale el 1,25?**
De simular día a día la fórmula de la app con la demanda sintética:
- pedidos cada 3, 4, 5 y 3–5 días al azar;
- llegada el día del plazo;
- ventas perdidas si se agota el stock.

Se eligió el menor multiplicador con el que los 12 productos superan el 90 % en los tres escenarios. Luego se confirmó con semillas nuevas dos veces (fases 9 y 10).

**¿Por qué no se reentrenaron los modelos con los datos nuevos?**
Porque son sintéticos y reentrenar con ellos solo ajustaría el modelo al generador. Además, el test original ya se usó una vez (SBA frente a mean_28) y no puede volver a servir para elegir. Reentrenar tiene sentido con datos reales y un protocolo fijado antes.

**¿Cómo evitan la fuga de información (usar el futuro para pronosticar)?**
- Los pronósticos son de origen fijo: después del origen, los rezagos usan predicciones, nunca ventas futuras.
- Hay pruebas automáticas que lo verifican: la paridad entre entrenamiento y app, y el seguimiento comparado con un pronóstico hecho antes de importar.

**¿Qué pasa con los días sin stock?**
Ese día la venta registrada es menor que la demanda (venta censurada). El seguimiento excluye las ventanas con días sin stock, y las simulaciones modelan ventas perdidas.

**¿Por qué rechazaron las mejoras de la fase 10 si ahorraban inventario?**
Porque el ahorro aparecía solo en las réplicas con las que se eligieron. Con réplicas nuevas, algún producto bajaba del 90 % (SKU-1007 al 87,8 %). La regla se fijó antes de ver resultados, y cambiarla después sería ajustar a conveniencia.

**¿Qué beneficio económico tiene?**
No está medido y no lo afirmamos. La curva servicio-inventario (fase 7) muestra cuánto inventario cuesta cada nivel de servicio. Cuantificar el beneficio requiere costos reales y un piloto comparado con la operación actual.

**¿Es seguro el servidor?**
- Solo escucha en el equipo local y valida las cabeceras Host y Origin.
- Limita el tamaño de las peticiones y rechaza datos mal formados.
- Es un servidor de demostración. Para producción harían falta autenticación, HTTPS y respaldos.

**¿Se puede reproducir?**
- Cada fase guarda su protocolo con huella SHA-256, sus semillas y sus resultados.
- Las pruebas reproducen las métricas publicadas.
- `MANIFEST_SHA256.csv` lista las huellas de todos los archivos.
- Limitación conocida: `training/entrenar_primer_modelo.py` necesita `predicciones_validacion_baselines.csv`, que no está en la entrega. Las métricas sí se reproducen desde los modelos guardados (`tests_consistencia.py`).

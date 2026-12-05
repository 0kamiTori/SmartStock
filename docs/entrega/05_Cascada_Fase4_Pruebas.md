# Cascada · Fase 4: Informe de pruebas

## 1. Propósito y estrategia

Este informe verifica que la aplicación cumple los requisitos y que el módulo de IA calcula lo mismo en la app que en el entrenamiento. La estrategia combina varios niveles:

| Nivel | Qué verifica | Herramienta |
|---|---|---|
| Unitario y de integración | Inferencia, pedido, importación, persistencia, validación | `tests.py` (unittest) |
| HTTP | Rutas, códigos de respuesta y seguridad de cabeceras | `tests.py`, con un servidor real en un puerto libre |
| Consistencia del modelo | Paridad entre entrenamiento y aplicación; métricas publicadas | `tests_consistencia.py` |
| Regresión de versiones | Mismo resultado que la versión anterior cuando el cambio no debe afectarlo | Scripts de comparación |
| De punta a punta | Importar → seguimiento → pronóstico por HTTP | Copia temporal de la app |
| Visual y de usabilidad | Pantalla en escritorio y móvil, consola sin errores | Chrome DevTools |

Todas las pruebas usan una **copia temporal** de los datos: nunca modifican el historial del usuario.

## 2. Entorno de pruebas

Windows 11, Python 3.12.16, NumPy 2.3.5, pandas 3.0.1. Última ejecución completa: 05/12/2026.

## 3. Casos de prueba automatizados

### 3.1 `tests.py` (16 pruebas)

| # | Prueba | Qué comprueba | Resultado |
|---:|---|---|---|
| 1 | `test_products` | Hay 12 productos | Pasa |
| 2 | `test_four_models_finite` | Los 4 métodos dan 30 días, valores finitos y no negativos, desde el origen 09/10/2026 | Pasa |
| 3 | `test_baseline_is_fixed` | El promedio de 28 días es constante en el horizonte | Pasa |
| 4 | `test_history_is_append_only` | Cada pronóstico se guarda en el historial | Pasa |
| 5 | `test_pending_reduces_reorder` | Las recepciones pendientes reducen el pedido y no cambian la fecha de agotamiento | Pasa |
| 6 | `test_safety_multiplier_in_order` | El pedido usa 1,25 × stock de seguridad en los 12 SKU | Pasa |
| 7 | `test_tracking_empty_then_no_leak` | Sin datos nuevos no hay ventanas; con datos nuevos, el seguimiento no usa ventas futuras | Pasa |
| 8 | `test_import_and_forecast` | Importar un día mueve el origen del pronóstico | Pasa |
| 9 | `test_atomic_rejection` | Un archivo con un salto de fechas no guarda nada | Pasa |
| 10 | `test_invalid_inputs` | Rechaza NaN, fechas repetidas, SKU desconocidos y recepciones negativas o infinitas | Pasa |
| 11 | `test_saved_model_predictions` | Los modelos reproducen predicciones de control con 8 decimales | Pasa |
| 12 | `test_import_rejects_non_text` | Rechaza un CSV que no es texto | Pasa |
| 13 | `test_import_incomplete_row_names_line` | Una fila incompleta indica la línea ("Línea 3") y no guarda nada | Pasa |
| 14 | `test_forecast_rejects_bad_types` | Rechaza booleanos y tipos no textuales | Pasa |
| 15 | `test_http_robustness` | Cuerpos inválidos → 400; Host ajeno → 403 en todas las rutas GET (incluida `/api/tracking`); Host correcto → 200 | Pasa |
| 16 | `test_http` | Productos y pronóstico por HTTP; un Origin ajeno → 403; la página carga | Pasa |

### 3.2 `tests_consistencia.py` (3 pruebas)

| # | Prueba | Qué comprueba | Resultado |
|---:|---|---|---|
| 1 | `test_variables_coinciden_con_preparacion` | Las variables de la app coinciden con las de entrenamiento y validación en 1.095 filas (diferencia < 10⁻⁶) | Pasa |
| 2 | `test_metricas_publicadas_se_reproducen` | MAE y RMSE de validación coinciden con `data/metrics.json` con 9 decimales | Pasa |
| 3 | `test_pronostico_recursivo_igual_al_entrenamiento` | El pronóstico recursivo de la app es idéntico al del script de entrenamiento | Pasa |

**Resultado global: 19 de 19 pruebas pasan.**

## 4. Pruebas adicionales

| Prueba | Resultado |
|---|---|
| Regresión 0.1.1 → 0.1.2: con multiplicador 1,0, ¿la sugerencia es idéntica a la versión anterior? | 48/48 combinaciones (12 SKU × 4 métodos) idénticas |
| Regresión 0.1.2 → 0.1.3: el pronóstico de 30 días tras reorganizar el código | 48/48 idénticos |
| De punta a punta por HTTP: importar 660 filas, calcular el seguimiento y pronosticar | Correcto: 88 ventanas por método; origen nuevo 03/12/2026 |
| Paridad de las simulaciones con la app: el primer pedido simulado es igual a la sugerencia de la app | Comprobado en cada ejecución de las fases 7 a 10 |
| Integridad: huellas SHA-256 de los 9 archivos de modelos y datos antes y después de cada fase | Sin cambios |
| Revisión visual a 1280 px y 390 px (móvil) | Sin desbordamiento horizontal; pronóstico, seguimiento e historial funcionan |
| Paquete de entrega extraído desde cero: pruebas y huellas del manifiesto | 19/19 pruebas; 0 discrepancias de huellas |

## 5. Defectos encontrados y corregidos

| Defecto | Severidad | Versión corregida | Prueba que lo cubre |
|---|---|---|---|
| Un campo `csv` no textual producía error 500 | Media | 0.1.1 (ahora 400) | `test_import_rejects_non_text`, `test_http_robustness` |
| Una fila incompleta daba un mensaje técnico sin línea | Baja | 0.1.1 | `test_import_incomplete_row_names_line` |
| `pending_receipts: true` se aceptaba como 1 | Media | 0.1.1 | `test_forecast_rejects_bad_types` |
| Las rutas GET no validaban la cabecera Host | Media (seguridad) | 0.1.1 (ahora 403) | `test_http_robustness` |
| Error 404 de `favicon.ico` en la consola | Baja | 0.1.4 (ahora 204) | Revisión visual |
| El historial no explicaba pedidos distintos para el mismo producto | Baja (usabilidad) | 0.1.4 | Revisión visual |

Las 4 pruebas nuevas de la versión 0.1.1 se ejecutaron contra el código 0.1.0 y **fallaban**, lo que confirma que detectan los defectos.

## 6. Lo que no se probó

- Carga y concurrencia: muchos usuarios a la vez.
- Navegadores distintos de Chrome.
- Accesibilidad con lectores de pantalla (solo se revisó la estructura).
- Cobertura de código medida con herramienta.
- La presentación de diapositivas no se revisó renderizada: no hay PowerPoint ni LibreOffice en el equipo.

## 7. Cómo ejecutar las pruebas

```
.venv\Scripts\python tests.py
.venv\Scripts\python tests_consistencia.py
```

## 8. Conclusión

La aplicación cumple los requisitos funcionales verificados. Los cálculos del módulo de IA en la app coinciden con los del entrenamiento. Los defectos encontrados se corrigieron y quedaron cubiertos por pruebas. Las pruebas verifican el **software**; no son evidencia de mejora del negocio.

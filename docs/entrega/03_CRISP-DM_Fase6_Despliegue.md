# CRISP-DM · Fase 6: Despliegue

## 1. Propósito

Esta fase describe cómo se pone el módulo de IA al servicio del usuario, cómo se vigila su desempeño y cómo se mantiene. También recoge el informe final y la revisión del proyecto.

## 2. Plan de despliegue

**Modalidad:** aplicación web **local** (versión 0.1.4). Corre en el equipo del usuario, en `http://127.0.0.1:8765`, sin cuentas ni servicios en la nube.

**Qué se despliega del módulo de IA:**

| Componente | Detalle |
|---|---|
| Modelos | `models/ridge.json`, `models/decision_tree.json`, `models/random_forest.json`, ajustados hasta el 10/08/2026, sin reentrenar |
| Referencia | Promedio de 28 días, calculado al vuelo |
| Política de pedido | `pedido = máx(0, techo(consumo en plazo + 1,25 × stock de seguridad − stock − recepciones pendientes))` |
| Método recomendado para reponer | Promedio de 28 días (decisión de la fase 5) |

**Cómo se usa el modelo en la app:**
1. El usuario elige un producto, un método y, opcionalmente, las recepciones pendientes.
2. La app toma la historia guardada en SQLite y pronostica 30 días desde el último día registrado, de forma recursiva y sin ventas futuras.
3. Suma el consumo de los días del plazo del proveedor y calcula el pedido sugerido y la fecha condicional de agotamiento.
4. El resultado queda guardado en un historial con la versión del modelo (huella SHA-256) y la huella de la historia usada.

**La app no envía compras:** la sugerencia requiere revisión humana.

## 3. Plan de monitoreo

La aplicación incluye una sección de **seguimiento del pronóstico** (`GET /api/tracking`), desde la versión 0.1.3:

- Cada 7 días, desde el 09/10/2026, cada método pronostica con la historia disponible hasta esa fecha y se compara con lo vendido después.
- Se informan el número de ventanas, el MAE, el WAPE y el sesgo por método, y el MAE por producto.
- Las ventanas con días sin stock se excluyen, porque la venta registrada no mide toda la demanda.

**Qué vigilar con cada importación de datos:**

| Indicador | Señal de alerta |
|---|---|
| Fecha del último dato | Días sin importar |
| Días faltantes | La importación los rechaza: no se rellenan con cero |
| WAPE del método de reposición | Por encima de 20 % de forma sostenida |
| Sesgo por producto | Subestimación persistente, con riesgo de faltantes |
| Días sin stock por producto | Aumento: puede indicar un stock de seguridad insuficiente |

## 4. Plan de mantenimiento

- **Reentrenar** solo ante deterioro confirmado y con un protocolo nuevo fijado antes. Se recomienda esperar de 8 a 12 semanas de ventas reales.
- **Versionar** cada cambio: la versión anterior se guarda en `versiones_previas/` (0.1.0 a 0.1.3).
- **Volver atrás:** basta copiar los archivos de la versión anterior. La política tiene una constante con nombre (`SAFETY_MULTIPLIER`).
- **Calidad de datos en la importación:**
  - días consecutivos, sin duplicados y sin reescribir el pasado;
  - cantidades finitas y no negativas;
  - SKU conocidos;
  - la importación es atómica: todo o nada.
- **Respaldo de la base:** copiar `runtime/inventario.sqlite3` antes de importaciones grandes.

## 5. Informe final: resultado del proyecto

| Elemento | Estado |
|---|---|
| Modelos Ridge, árbol y bosque | Implementados, guardados y verificados (paridad con el entrenamiento) |
| Selección del método para reponer | Promedio de 28 días, confirmado en validación, fase 6 y demostración |
| Política de pedido | 1,25 × stock de seguridad, para 90 % por producto con pedidos cada 3–5 días (confirmado dos veces con datos sintéticos) |
| Aplicación local | Funcionando: pronóstico, importación, historial, exportación CSV y seguimiento |
| Validación con datos reales | **Pendiente** |
| Beneficio económico | **No medido** |

## 6. Revisión del proyecto (lecciones aprendidas)

1. **El método más preciso día a día no es el mejor para reponer.** El bosque gana en MAE diario, pero el promedio de 28 días gana en consumo durante el plazo.
2. **El stock de seguridad pesa más que el modelo** en el servicio logrado.
3. **Los supuestos operativos importan:** el día de llegada del pedido cambió mucho los resultados (de 55 % a 80 % de servicio sin stock de seguridad).
4. **La confirmación con datos nuevos evita el sobreajuste:** tres mejoras que parecían ahorrar inventario no se sostuvieron.
5. **Separar el test y fijar protocolos** permite afirmar solo lo que se midió.

## 7. Requisitos para un piloto real

- Servidor con HTTPS, autenticación y roles.
- Respaldo y restauración automáticos.
- Bitácora de cambios de datos y modelos.
- Ventas reales, con registro de días sin stock, plazos reales de entrega y costos de faltante y de inventario.
- Comparación con la operación actual durante un período acordado.

## 8. Instrucciones de puesta en marcha

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```

Después, abrir http://127.0.0.1:8765. Detalle en `README.md`.

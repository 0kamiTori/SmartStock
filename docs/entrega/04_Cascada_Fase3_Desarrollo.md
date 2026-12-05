# Cascada · Fase 3: Informe de desarrollo

## 1. Propósito

Este informe documenta la implementación de la aplicación empresarial SmartStock AI (versión 0.1.4): qué se construyó, cómo está organizado el código, qué requisitos cubre y cómo evolucionó.

## 2. Requisitos implementados (trazabilidad)

| Requisito | Implementación | Archivo |
|---|---|---|
| Consultar productos con su stock y fecha del último dato | `Store.products()`, `GET /api/products` | `core.py`, `app.py` |
| Pronosticar 30 días con cuatro métodos | `Store.forecast()`, `predict_path()`, `POST /api/forecast` | `core.py` |
| Calcular consumo en plazo y pedido sugerido | Fórmula con 1,25 × stock de seguridad y recepciones pendientes | `core.py` |
| Estimar la fecha condicional de agotamiento | Acumulado del pronóstico frente al stock | `core.py` |
| Importar ventas nuevas sin corromper la historia | `Store.import_csv()`: atómica y validada, `POST /api/import` | `core.py` |
| Guardar y exportar escenarios | Tabla `forecasts`; `GET /api/history`, `GET /api/export` (CSV) | `core.py`, `app.py` |
| Mostrar métricas de validación | `GET /api/metrics` | `app.py` |
| Medir el error real con datos nuevos | `Store.tracking()`, `GET /api/tracking` | `core.py` |
| Interfaz web en español, adaptable a móvil | Página única | `static/index.html` |
| No enviar compras automáticamente | La sugerencia se muestra para revisión humana | Diseño |

## 3. Arquitectura

```
Navegador (static/index.html)
        │  HTTP local (JSON)
        ▼
app.py  ── ThreadingHTTPServer en 127.0.0.1:8765
        │  rutas, validación de cabeceras, límites de tamaño
        ▼
core.py ── clase Store: inferencia, política de pedido, importación, seguimiento
        │                 │                    │
        ▼                 ▼                    ▼
 SQLite (runtime/)   models/*.json      data/ (catálogo, plazos, métricas)
```

- **Estilo:** monolito ligero de tres capas: presentación (HTML y JavaScript), servicio HTTP y lógica de dominio, y persistencia en SQLite.
- **Sin dependencias web externas:** el servidor es el de la biblioteca estándar de Python. El cálculo usa NumPy.

| Módulo | Líneas | Responsabilidad |
|---|---:|---|
| `core.py` | 168 | Variables, inferencia de los tres modelos, pronóstico recursivo, pedido, importación, seguimiento y persistencia |
| `app.py` | 59 | Servidor HTTP, rutas, seguridad de cabeceras y manejo de errores |
| `static/index.html` | 24 (minificado) | Interfaz: pronóstico, validación, importación, seguimiento e historial |

## 4. Modelo de datos (SQLite)

| Tabla | Campos | Uso |
|---|---|---|
| `daily` | `sku`, `date`, `sales`, `stock`; clave primaria (`sku`, `date`) | Historia diaria por producto; solo se añaden días |
| `forecasts` | `id`, `created`, `payload` (JSON) | Escenarios calculados, con versión del modelo y huella de la historia |
| `imports` | `id`, `created`, `rows`, `sha256` | Registro de cada importación |

La base se crea automáticamente al primer arranque con los datos de `data/serie_diaria_sku.csv`.

## 5. Interfaz de programación (API local)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/` | Página de la aplicación |
| GET | `/api/products` | Productos con stock y fecha del último dato |
| GET | `/api/history` | Últimos 100 escenarios |
| GET | `/api/export` | Escenarios en CSV |
| GET | `/api/metrics` | Métricas de validación |
| GET | `/api/tracking` | Seguimiento del error con días posteriores al 09/10/2026 |
| POST | `/api/forecast` | `{"sku", "model", "pending_receipts"}` → pronóstico de 30 días y pedido sugerido |
| POST | `/api/import` | `{"csv"}` → importa días nuevos (columnas `sku,date,sales_qty,ending_stock_balance`) |

Detalle en `API.md`.

## 6. Lógica principal

**Pronóstico.**
- El promedio de 28 días se fija en el origen.
- Ridge, árbol y bosque pronostican de forma recursiva: cada predicción alimenta los rezagos del día siguiente.
- Las variables se calculan con la misma función usada en el entrenamiento (`features`).

**Pedido sugerido.**
```
pedido = máx(0, techo(consumo en plazo + 1,25 × stock de seguridad del catálogo − stock − recepciones pendientes))
```

**Importación.**
- Columnas obligatorias y máximo de 20.000 filas.
- Fechas ISO; cantidades finitas, no negativas y no booleanas.
- SKU conocidos y sin duplicados.
- Días consecutivos desde el último registrado.
- Se ejecuta en una transacción: ante cualquier error no se guarda nada, y el mensaje indica la línea.

**Seguimiento.** Pronostica en fechas de corte cada 7 días con la historia hasta el corte y compara con lo vendido. Excluye las ventanas con días sin stock.

## 7. Seguridad (alcance local)

- Escucha solo en `127.0.0.1`.
- Valida la cabecera `Host` en todas las rutas, como defensa contra *DNS rebinding*, y la cabecera `Origin` en las peticiones POST.
- Exige `Content-Type: application/json` y cuerpos de 1 byte a 4 MB.
- Cabeceras de seguridad: `Content-Security-Policy`, `X-Content-Type-Options: nosniff` y `Cache-Control: no-store`.
- Los errores internos devuelven un mensaje genérico y se registran localmente.

## 8. Herramientas y entorno de desarrollo

| Elemento | Versión |
|---|---|
| Python | 3.12.16 |
| NumPy | 2.3.5 |
| pandas | 3.0.1 (entrenamiento, pruebas y simulaciones) |
| Base de datos | SQLite (biblioteca estándar) |
| Sistema | Windows 11 |

## 9. Historial de versiones

| Versión | Fecha | Cambios principales |
|---|---|---|
| 0.1.0 | 30/11/2026 | Interfaz, API local, SQLite, tres modelos, importación atómica, historial |
| 0.1.1 | 04/12/2026 | Robustez: 4 defectos corregidos (validación de tipos, mensajes por línea, cabecera Host en GET); pruebas de consistencia |
| 0.1.2 | 04/12/2026 | Stock de seguridad × 1,25 (aprobado por el usuario, basado en la fase 9) |
| 0.1.3 | 04/12/2026 | Seguimiento del error (`/api/tracking`); datos sintéticos de demostración |
| 0.1.4 | 04/12/2026 | Historial con recepciones y stock de seguridad; revisión visual; respuesta 204 a `/favicon.ico` |

Cada versión anterior se conserva en `versiones_previas/`. El detalle está en `CAMBIOS.md` e `INFORME_CAMBIOS.md`.

## 10. Decisiones de diseño y limitaciones

- **Servidor de la biblioteca estándar:** ninguna dependencia externa y fácil de ejecutar, pero adecuado solo para uso local.
- **Historia de solo agregar:** evita reescribir el pasado, a cambio de exigir que la fuente se corrija antes de importar.
- **Modelos en JSON propios:** reproducibles y sin scikit-learn en ejecución.
- **Limitaciones:** sin autenticación ni HTTPS; un solo almacén; los SKU nuevos requieren ampliar el catálogo y reentrenar.

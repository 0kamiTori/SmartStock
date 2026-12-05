# Cascada · Fase 5: Informe de despliegue

## 1. Propósito

Este informe describe cómo se instala, se pone en marcha y se mantiene la aplicación SmartStock AI (versión 0.1.4), y qué hace falta para pasar de la demostración local a un piloto.

## 2. Entorno de despliegue

| Elemento | Requisito |
|---|---|
| Sistema operativo | Windows 10/11 (probado en Windows 11); el código es Python estándar |
| Python | 3.12 |
| Dependencias | `numpy==2.3.5`, `pandas==3.0.1` (`requirements.txt`) |
| Red | Ninguna: la app escucha solo en el equipo local |
| Disco | ~15 MB del proyecto más el entorno virtual (~140 MB) |

## 3. Contenido del paquete de entrega

| Carpeta o archivo | Contenido |
|---|---|
| `app.py`, `core.py`, `static/` | Aplicación |
| `models/` | Modelos del módulo de IA (JSON) |
| `data/` | Catálogo, plazos, métricas, serie base y datos de demostración (`data/demo/`) |
| `runtime/inventario.sqlite3` | Base lista para la demostración: datos base más 55 días sintéticos, sin escenarios guardados |
| `tests.py`, `tests_consistencia.py` | Pruebas |
| `training/` | Preparación, entrenamiento y evaluaciones (fases 5 a 10) |
| `docs/` | Informes, presentación y guion de sustentación |
| `versiones_previas/` | Versiones anteriores para volver atrás |
| `MANIFEST_SHA256.csv` | Huella SHA-256 de cada archivo, para verificar la integridad |

## 4. Procedimiento de instalación

1. Descomprimir el archivo y abrir una terminal en la carpeta `SmartStock_AI_Inventario`.
2. Crear el entorno virtual e instalar las dependencias:
   ```
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```
3. Verificar la instalación (deben pasar 16 + 3 pruebas):
   ```
   .venv\Scripts\python tests.py
   .venv\Scripts\python tests_consistencia.py
   ```
4. Arrancar la aplicación:
   ```
   .venv\Scripts\python app.py
   ```
   Si el puerto está ocupado, usar `.venv\Scripts\python app.py 8766`.
5. Abrir http://127.0.0.1:8765 en el navegador. Para detener, pulsar Ctrl+C en la terminal.

## 5. Verificación posterior al despliegue

| Comprobación | Resultado esperado |
|---|---|
| La página carga | Aviso de datos sintéticos y lista de 12 productos con stock al 03/12/2026 |
| Pronóstico de SKU-1010 con el promedio de 28 días | Línea con consumo en plazo, "Stock de seguridad: 193,75 (1,25 × 155 del catálogo)" y pedido sugerido |
| Calcular seguimiento | 88 ventanas por método; promedio de 28 días con MAE 13,9 |
| Historial | Se añade una fila con recepciones y stock de seguridad |
| Integridad | Las huellas coinciden con `MANIFEST_SHA256.csv` |

## 6. Operación

- **Actualizar datos:** en "Actualizar el histórico", cargar un CSV con columnas `sku,date,sales_qty,ending_stock_balance` y días consecutivos posteriores al último de cada producto. La importación es todo o nada.
- **Respaldo:** copiar `runtime/inventario.sqlite3` antes de importaciones importantes.
- **Volver al estado de demostración:** detener la app, borrar `runtime/inventario.sqlite3` (se recrea con los datos base) e importar `data/demo/ventas_sinteticas_2026-10-10_a_2026-12-03.csv`.
- **Exportar escenarios:** enlace "Descargar CSV" del historial.

## 7. Plan de reversión (*rollback*)

- Cada versión anterior del código está en `versiones_previas/<versión>/`. Para volver atrás, se copian esos archivos sobre los actuales y se ejecutan las pruebas.
- El cambio de política de la versión 0.1.2 (multiplicador 1,25) se revierte cambiando la constante `SAFETY_MULTIPLIER` a 1,0 en `core.py`. Con 1,0 se comprobó que se recupera exactamente la sugerencia anterior.

## 8. Mantenimiento

- **Correctivo:** cada defecto se corrige con una prueba que lo reproduzca y se registra en `CAMBIOS.md` e `INFORME_CAMBIOS.md`.
- **Evolutivo:**
  - reentrenar solo con datos reales y un protocolo fijado antes;
  - SKU nuevos requieren ampliar el catálogo y los plazos, y reentrenar.
- **Monitoreo:** revisar la sección de seguimiento después de cada importación (WAPE, sesgo y días sin stock).

## 9. Limitaciones del despliegue actual

- Es un despliegue **local de demostración**: sin autenticación, sin HTTPS y para un solo usuario a la vez en su equipo.
- Los datos incluidos son **sintéticos**.
- No hay respaldo automático ni bitácora de auditoría.

## 10. Requisitos para un piloto en producción

1. Servidor de aplicaciones con HTTPS, autenticación y roles (encargado de inventario, administrador).
2. Base de datos con respaldos automáticos y restauración probada.
3. Bitácora de cambios de datos, modelos y parámetros.
4. Integración con la fuente real de ventas e inventario, con registro de días sin stock.
5. Plan de comparación con la operación actual y criterios de aceptación acordados con el negocio.

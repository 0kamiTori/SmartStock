# CRISP-DM · Fase 6: Despliegue

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides · Versión del proyecto 0.3.0 · 05/12/2026*

## 1. Propósito

Esta fase explica tres cosas: cómo se pone el módulo de IA al servicio del usuario, cómo se vigila su desempeño y cómo se mantiene. También recoge el informe final y la revisión del proyecto.

## 2. Plan de despliegue

**Modalidad:** aplicación web de demostración académica (versión 0.3.0), disponible de dos formas:

| Forma | Dirección | Base de datos |
|---|---|---|
| Local | `http://127.0.0.1:8765` | SQLite en `runtime/` |
| Nube (Render) | https://smartstock-ai-tvbw.onrender.com | PostgreSQL en Neon (compartida) |
| Nube (Vercel) | https://smart-stock-teto14.vercel.app | PostgreSQL en Neon (compartida) |

Las dos direcciones en la nube usan la **misma base**: lo que se hace en una se ve en la otra. El código está en GitHub (`0kamiTori/SmartStock`); cada cambio en la rama `main` se publica solo en ambas plataformas.

**Acceso:** desde la 0.3.0 hay que iniciar sesión. Los roles son tres:
- **Consulta:** ver datos y pronosticar.
- **Auditor:** además, crear y contar auditorías.
- **Aprobador:** además, cerrar auditorías, aplicar ajustes, importar, descargar respaldos y ver el registro de accesos.

**Qué se despliega del módulo de IA:**

| Componente | Detalle |
|---|---|
| Modelos | `models/ridge.json`, `models/decision_tree.json`, `models/random_forest.json`, ajustados hasta el 10/08/2026; sin reentrenar (la reproducción del 05/12/2026 dio modelos idénticos) |
| Referencia | Promedio de 28 días, calculado al vuelo |
| Política de pedido | `pedido = máx(0, techo(consumo en plazo + 1,25 × stock de seguridad − stock − recepciones pendientes))` |
| Método recomendado para reponer | Promedio de 28 días (decisión de la fase 5) |

**Cómo se usa el modelo en la app:**
1. El usuario elige un producto, un método y, si las hay, las recepciones pendientes.
2. La app toma la historia guardada y pronostica 30 días desde el último día registrado, de forma recursiva y sin usar ventas futuras.
3. Suma el consumo de los días del plazo del proveedor y calcula el pedido sugerido y la fecha condicional de agotamiento.
4. El resultado se guarda en un historial, con la versión del modelo (huella SHA-256) y la huella de la historia usada.

**La app no envía compras:** cada sugerencia la revisa una persona.

**Módulo complementario (desde 0.2.0): control y auditoría de almacenes ficticios.**
- Tres almacenes inventados (Bucaramanga, Floridablanca y Girón) reparten el stock del histórico por ubicaciones.
- Se hacen conteos cíclicos, con clasificación ABC y la opción de contar "a ciegas" (sin ver la cantidad del sistema).
- Al cerrar, se calcula la exactitud del inventario (IRA) y se pueden aplicar ajustes, que quedan en un kárdex.
- Cada auditoría cerrada se encadena con huellas SHA-256, para detectar alteraciones.

Este módulo **no cambia** los pronósticos ni la política de pedido.

## 3. Plan de monitoreo

La sección **Seguimiento del pronóstico** (`GET /api/tracking`, desde la 0.1.3) funciona así:
- Cada 7 días desde el 09/10/2026, cada método pronostica con la historia disponible hasta esa fecha.
- Ese pronóstico se compara con lo vendido después.
- Se informan el número de ventanas, el MAE (error absoluto medio), el WAPE (error total sobre ventas totales) y el sesgo por método.
- Las ventanas con días sin stock se excluyen: esos días la venta registrada no mide toda la demanda.

Con los 55 días sintéticos de demostración, el promedio de 28 días tiene el menor error en plazo (MAE 13,9; WAPE 14,6 %), seguido del bosque (15,3). El valor es el mismo en local, en Render y en Vercel.

**Qué vigilar con cada importación de datos:**

| Indicador | Señal de alerta |
|---|---|
| Fecha del último dato | Días sin importar |
| Días faltantes | La importación los rechaza: no se rellenan con cero |
| WAPE del método de reposición | Por encima de 20 % de forma sostenida |
| Sesgo por producto | Subestimación persistente, con riesgo de faltantes |
| Días sin stock por producto | Aumento: puede indicar un stock de seguridad insuficiente |
| IRA de las auditorías | Exactitud por debajo de la meta: los datos de stock pierden confiabilidad |
| Registro de accesos | Muchos `login_fallido` o bloqueos seguidos |

## 4. Plan de mantenimiento

- **Reentrenar** solo ante un deterioro confirmado y con un protocolo nuevo fijado antes. Se recomienda esperar de 8 a 12 semanas de ventas reales.
- **Reproducir:** `training/reproduccion_2026-12-05/` muestra cómo volver a entrenar y comprobar que se obtiene lo mismo.
- **Versionar:** cada cambio guarda la versión anterior en `versiones_previas/` (0.1.0 a 0.2.0) y en etiquetas de git (`v0.1.6`, `v0.2.0`, `v0.3.0`).
- **Volver atrás:** basta volver a la etiqueta anterior. La política de pedido tiene una constante con nombre (`SAFETY_MULTIPLIER`).
- **Calidad de datos en la importación:**
  - días consecutivos, sin duplicados y sin reescribir el pasado;
  - cantidades finitas y no negativas;
  - solo SKU conocidos;
  - todo o nada: si una fila falla, no se guarda ninguna.
- **Respaldo:** `respaldo.py` exporta todas las tablas con la huella SHA-256 de cada una y restaura en una base vacía. Se probó con los datos reales de Neon (sección 5). Neon guarda además un historial para volver la base a un instante pasado.
- **Cuentas:** `auth.py` crea usuarios, cambia contraseñas y desactiva cuentas.

## 5. Informe final: resultado del proyecto

| Elemento | Estado |
|---|---|
| Modelos Ridge, árbol y bosque | Implementados, guardados y verificados: paridad con el entrenamiento y **entrenamiento reproducido byte a byte** |
| Selección del método para reponer | Promedio de 28 días, confirmado en validación, en la fase 6 y en la demostración |
| Política de pedido | 1,25 × stock de seguridad, para 90 % de servicio por producto con pedidos cada 3–5 días (confirmado dos veces con datos sintéticos) |
| Aplicación | Funcionando en local, Render y Vercel: pronóstico, importación, historial, seguimiento, almacenes y auditorías |
| Seguridad | Inicio de sesión, 3 roles, separación de funciones, bloqueo por intentos, cookies seguras y registro de accesos |
| Respaldo y restauración | **Probados** con los datos de Neon en PostgreSQL y SQLite vacíos: tablas idénticas por huella SHA-256 y cadena de auditorías íntegra (`docs/evidencias/prueba_restauracion_2026-12-05.json`) |
| Pruebas automáticas | 43 de 43 pasan |
| Validación con datos reales | **Pendiente** |
| Beneficio económico | **No medido** |

## 6. Revisión del proyecto (lecciones aprendidas)

1. **El método más preciso día a día no es el mejor para reponer.** El bosque gana en MAE diario, pero el promedio de 28 días gana en el consumo durante el plazo.
2. **El stock de seguridad pesa más que el modelo** en el servicio logrado.
3. **Los supuestos operativos importan:** el día de llegada del pedido cambió mucho los resultados (de 55 % a 80 % de servicio sin stock de seguridad).
4. **Confirmar con datos nuevos evita el sobreajuste:** tres mejoras que parecían ahorrar inventario no se sostuvieron.
5. **Separar el test y fijar los protocolos** permite afirmar solo lo que se midió.
6. **Las pruebas encuentran defectos reales:** la prueba de bloqueo descubrió que los intentos fallidos no se guardaban (la transacción se deshacía), y se corrigió antes de publicar.

## 7. Requisitos para un piloto real

Ya cubiertos en la 0.3.0:
- HTTPS (lo dan Render y Vercel).
- Autenticación y roles.
- Respaldo y restauración probados.
- Registro de accesos y cadena de auditorías.

Faltan:
- Ventas reales, con registro de días sin stock, plazos de entrega medidos y costos de faltante y de inventario.
- Comparación con la operación actual durante un período acordado.
- Respaldos automáticos programados.
- Doble factor de autenticación.
- Recuperación de contraseña.
- Límite de peticiones por dirección IP.

## 8. Instrucciones de puesta en marcha

**Local:**
```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
set SMARTSTOCK_DEMO_USERS=1
.venv\Scripts\python app.py
```
Abrir http://127.0.0.1:8765 e iniciar sesión con un usuario de demostración. Esos usuarios son solo para uso local; sus contraseñas están en `auth.py`.

**Nube:** abrir cualquiera de las dos direcciones de la sección 2 con las cuentas que entrega el equipo. El detalle del despliegue está en `DESPLIEGUE.md`.

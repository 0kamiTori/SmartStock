# SmartStock AI: inventario predictivo

Versión 0.1.0, 30/11/2026. Grupo D192P.
Julian Hernando Perez Villamizar, Juan David Paredes Cubides y John Eduardo Ortiz Castellanos.

## Iniciar en Windows

1. Extraer el ZIP completo y entrar en esta carpeta.
2. Instalar Python 3.12 y ejecutar `python -m venv .venv`.
3. Ejecutar `.venv\Scripts\python -m pip install -r requirements.txt`.
4. Ejecutar `.venv\Scripts\python app.py`.
5. Abrir http://127.0.0.1:8765. Detener con Ctrl+C.

El servidor solo escucha en el equipo local. No necesita cuentas, API de pago ni servicios en nube. Si el puerto está ocupado, usar `python app.py 8766`.

## Funciones implementadas

- Catálogo de 12 productos, stock y fecha de la última lectura.
- Pronóstico recursivo de 30 días con Ridge, árbol y bosque aleatorio; referencia de promedio de 28 días.
- Consumo acumulado durante el plazo nominal del proveedor.
- Agotamiento condicional dentro de 30 días, sin entradas, mermas ni transferencias.
- Pedido sugerido = máximo(0, techo(consumo en plazo + 1,25 × stock de seguridad del catálogo - stock - recepciones pendientes declaradas)). El 1,25 (versión 0.1.2) se eligió por simulación con demanda sintética para un 90 % de servicio en cada producto con pedidos cada 3 a 5 días (`training/fase_09`); no está validado con datos reales ni económicamente. La versión anterior (multiplicador 1) está en `versiones_previas/0.1.1/`.
- Importación transaccional de nuevos días y exportación CSV de escenarios.
- Historial en SQLite con modelo, huella de pesos, fecha de origen y huella de historia usada.

## Qué datos representa

El histórico inicial es sintético y termina el 9/10/2026. La primera ejecución muestra escenarios desde esa fecha; no simula que el almacén esté actualizado al día de hoy. Los modelos conservan su ajuste hasta 10/08/2026. Usar historia posterior como entrada no supone reentrenarlos ni genera métricas de test nuevas.

Los resultados históricos están en `data/metrics.json`. Para ventas diarias, el bosque tiene menor MAE de validación y Ridge menor RMSE. Para consumo durante reposición se conserva el promedio de 28 días como opción inicial. No hay selección por SKU ni compras automáticas.

## Actualizar el histórico

Usar la estructura de `data/importacion_ejemplo.csv`. Cada producto debe continuar desde el día siguiente a su última lectura, sin saltos ni duplicados. Incluir explícitamente días sin ventas si se ha comprobado que el registro está completo. No se rellenan ausencias silenciosamente.

Los SKU nuevos necesitan ampliar catálogo, plazos y reentrenar modelos; esta versión los rechaza. Las existencias importadas se toman como lecturas suministradas: este esquema agregado no concilia compras o mermas porque no contiene el detalle transaccional.

## Pruebas y entrenamiento

Ejecutar `python tests.py` (funcionamiento, validación y HTTP) y `python tests_consistencia.py` (paridad entre entrenamiento e inferencia y reproducción de `data/metrics.json`, solo inferencia). Las pruebas usan una base temporal, sin modificar tu historial.
`training/entrenar_primer_modelo.py` requiere `training/predicciones_validacion_baselines.csv`, que no está incluido en esta entrega; ese script no es reproducible sin ese archivo.
Para reproducir el entrenamiento anterior: `python training/entrenar_experimento_03.py`. Genera modelos en `training/experimento_03/`; no sustituye automáticamente los modelos activos de `models/`.
Para actualizar un modelo activo se debe fijar el protocolo, evaluar un período independiente, revisar resultados y conservar la versión previa antes de reemplazar su JSON.

## Alcance de esta entrega

Es un prototipo local funcional, con datos y evaluación experimentales. No incluye autenticación multiusuario ni despliegue empresarial. Antes de publicarlo se necesitan HTTPS, control de acceso, servidor de aplicación apropiado, copias de seguridad probadas, retención de datos y validación de negocio. Nunca exponer directamente `app.py` a Internet.

Ver `CRISP_DM.md`, `CAMBIOS.md`, `INFORME_CAMBIOS.md`, `API.md` y `MANIFEST_SHA256.csv`. El manifiesto corresponde a la entrega 0.1.0; los archivos modificados en 0.1.1 conservan su versión anterior en `versiones_previas/0.1.0/`, y los modificados en 0.1.2 en `versiones_previas/0.1.1/`. Las simulaciones de las fases 7 a 9 comprueban la huella de `core.py` 0.1.1; para volver a ejecutarlas hay que usar esa versión.

## Datos de demostración y seguimiento (0.1.3)

- `data/demo/ventas_sinteticas_2026-10-10_a_2026-12-03.csv`: **ventas y existencias sintéticas** de 55 días para los 12 SKU, en formato de importación. Se generan con `training/demo/generar_datos_demo.py` (generador de la fase 6, semilla 11000, existencias simuladas con la política de la app). `detalle_simulacion_demo.csv` añade la demanda sin censurar, los pedidos y las recepciones.
- La entrega incluye `runtime/inventario.sqlite3` con los datos base y estos 55 días ya importados, sin escenarios guardados. Para empezar de cero: detener la app, borrar ese archivo (la app lo recrea con los datos base) e importar el CSV desde la pantalla.
- La sección "Seguimiento del pronóstico" (`GET /api/tracking`) mide el error de cada método con los días posteriores al 09/10/2026. Con estos datos es una demostración del procedimiento, no evidencia de desempeño real.

## Sustentación y reproducibilidad (0.1.4)

- Guion de la demostración y preguntas probables del jurado: `docs/GUION_SUSTENTACION.md`.
- Presentación actualizada: `docs/SmartStock_AI_Modelado_Inventario_v0.1.4.pptx`. Conserva las 18 diapositivas originales y añade las fases 6 a 10 y la app 0.1.4. La versión original sigue en `docs/`.
- Los PDF de `docs/` (guía, informes y pitch) corresponden a la entrega 0.1.0 y no se modificaron. El estado vigente está en `CRISP_DM.md`, `INFORME_CAMBIOS.md` y la presentación v0.1.4.
- `training/entrenar_primer_modelo.py` no puede ejecutarse completo: necesita `predicciones_validacion_baselines.csv`, que no viene en la entrega. Las métricas publicadas sí se reproducen desde los modelos guardados con `tests_consistencia.py`.
- `MANIFEST_SHA256.csv` se regeneró en 0.1.4 para todos los archivos, salvo `.venv`, `__pycache__` y `runtime` (la base local cambia con el uso). El manifiesto de 0.1.0 está en `versiones_previas/0.1.3/MANIFEST_SHA256.csv`.

## Informes de entrega (CRISP-DM y Cascada)

En `docs/entrega/`, en Word (.docx) y con su fuente en Markdown (.md):

| Informe | Archivo |
|---|---|
| CRISP-DM fase 1 · Comprensión del negocio | `01_CRISP-DM_Fase1_Comprension_del_Negocio` |
| CRISP-DM fase 2 · Comprensión de los datos | `02_CRISP-DM_Fase2_Comprension_de_los_Datos` |
| CRISP-DM fase 3 · Preparación de los datos | `03_CRISP-DM_Fase3_Preparacion_de_los_Datos` |
| CRISP-DM fase 4 · Modelado | `04_CRISP-DM_Fase4_Modelado` |
| CRISP-DM fase 5 · Evaluación | `05_CRISP-DM_Fase5_Evaluacion` |
| CRISP-DM fase 6 · Despliegue | `06_CRISP-DM_Fase6_Despliegue` |
| Cascada fase 3 · Desarrollo | `07_Cascada_Fase3_Desarrollo` |
| Cascada fase 4 · Pruebas | `08_Cascada_Fase4_Pruebas` |
| Cascada fase 5 · Despliegue | `09_Cascada_Fase5_Despliegue` |

## Despliegue en la nube

Render, Vercel y base de datos Neon: ver `DESPLIEGUE.md`.

## Almacenes y auditoría (0.2.0)

Pestaña **Almacenes y auditoría** de la interfaz:
- **Tres almacenes ficticios** (Bucaramanga, Floridablanca, Girón) con inventario por ubicación (pasillo-estante-nivel). Se siembran repartiendo el último saldo del histórico, así que al inicio cuadran con él.
- **Clasificación ABC** por valor consumido en 90 días y **frecuencia de conteo** por clase (30/90/180 días, supuesto editable en `data/almacenes.json`).
- **Cobertura**: días que alcanza el stock al consumo medio de 28 días; se marca si es menor que el plazo del proveedor.
- **Auditoría por conteo cíclico**: alcance (todo, pendientes, clase ABC o categoría), conteo a ciegas, tolerancia, conteo manual o **simulado** (sintético, para demostración), cierre con IRA, exactitud en valor, faltantes y sobrantes por clase ABC.
- **Ajustes aprobados** con responsable y **kárdex**; **conciliación** con el histórico.
- **Integridad**: cada auditoría cerrada guarda una huella SHA-256 encadenada con la anterior; "Verificar integridad" detecta cualquier alteración posterior.
- Exportación CSV de cada auditoría. Pruebas: `python tests_almacenes.py` (14).

Los ajustes no cambian el histórico de ventas ni los modelos. No hay autenticación: el nombre del auditor y del aprobador es declarativo.

## Acceso con usuario y rol, respaldo y reproducibilidad (0.3.0)

- **Inicio de sesión obligatorio.** Roles: *consulta* (ver y pronosticar), *auditor* (además, crear y contar auditorías) y *aprobador* (además, cerrar, ajustar, importar, respaldar y ver accesos). Quien crea una auditoría no puede cerrarla.
- **Cuentas:** `python auth.py crear USUARIO "Nombre" ROL` (pide la contraseña). Con `DATABASE_URL` actúa sobre Neon.
- **Uso local de demostración:** `SMARTSTOCK_DEMO_USERS=1` crea `consulta`, `auditor` y `aprobador` con contraseñas conocidas (ver `auth.py`). **Nunca** activarlo en un despliegue público.
- **Respaldo:** botón "Descargar respaldo" (aprobador) o `python respaldo.py exportar archivo.json --con-usuarios`; `verificar` comprueba las huellas; `restaurar archivo.json DESTINO` lo carga en una base vacía (carpeta nueva o URL PostgreSQL). Prueba con los datos de Neon: `docs/evidencias/prueba_restauracion_2026-12-05.json`. Neon ofrece además restauración a un instante pasado.
- **Reproducción del entrenamiento:** `training/reproduccion_2026-12-05/` (modelos idénticos byte a byte a `models/`).
- Pruebas: `tests.py` (16), `tests_consistencia.py` (3), `tests_almacenes.py` (14), `tests_seguridad.py` (10).

## Documentación y sustentación

- Informes CRISP-DM (01–03) y cascada (04–06): `docs/entrega/` (.md y .docx).
- Capturas de la interfaz: `docs/capturas/`.
- Guion para los tres integrantes: `docs/GUION_SUSTENTACION.md`.
- Material de sustentación: `docs/sustentacion/` (qué exponer, preguntas probables y qué estudiar).

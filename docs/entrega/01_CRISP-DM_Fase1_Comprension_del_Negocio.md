# CRISP-DM · Fase 1: Comprensión del negocio

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides · Versión del proyecto 0.3.0 · 05/12/2026*

## 1. Propósito de la fase

Esta fase define **qué problema del negocio** se quiere resolver, **cómo se sabrá si se resolvió** y **qué no entra en el proyecto**. Todo lo que viene después (datos, modelos, evaluación y aplicación) se justifica con lo acordado aquí.

## 2. Contexto y problema

Un encargado de inventario de una empresa de consumo masivo (abarrotes, bebidas, aseo) decide cada pocos días **cuánto pedir** de cada producto. Si pide poco, el producto se agota y se pierden ventas. Si pide mucho, inmoviliza dinero y espacio en la bodega. Hoy esa decisión se toma con la experiencia y con el stock del día, sin una estimación explícita de cuánto se venderá mientras llega el pedido.

**Pregunta de negocio:** ¿cuántas unidades conviene pedir de cada producto para no quedarse sin existencias mientras llega el pedido, sin acumular inventario de más?

## 3. Objetivos del negocio

| # | Objetivo | Cómo se aborda en el proyecto |
|---:|---|---|
| 1 | Anticipar las ventas registradas y el consumo de inventario de cada producto | Pronóstico diario a 30 días por SKU |
| 2 | Apoyar la decisión de reposición | Pedido sugerido = consumo esperado durante el plazo + stock de seguridad − stock − recepciones pendientes |
| 3 | Anticipar agotamientos | Fecha condicional de agotamiento si no llega mercancía |
| 4 | Conservar evidencia de cada decisión | Historial de escenarios con la versión del modelo y la huella de los datos |
| 5 | Controlar la exactitud del inventario (ampliación del 05/12/2026) | Auditorías por conteo cíclico en almacenes ficticios |

**La aplicación no compra sola.** Cada sugerencia la revisa una persona: es una herramienta de apoyo a la decisión.

## 4. Interesados y usuarios

| Interesado | Interés | Rol en la aplicación |
|---|---|---|
| Encargado de inventario | Decidir cuánto pedir y cuándo | Consulta (y auditor, si cuenta) |
| Jefe de inventario o bodega | Aprobar ajustes y controlar la exactitud | Aprobador |
| Auditor de inventario | Contar y registrar diferencias | Auditor |
| Equipo del proyecto (grupo D192P) | Construir, evaluar y documentar | Desarrollo |
| Docente evaluador | Verificar el método y los resultados | Consulta (cuenta "jurado") |

## 5. Evaluación de la situación

**Recursos disponibles:**
- Datos sintéticos de movimientos de inventario: 12 productos y 150 días.
- Catálogo con costos y parámetros de inventario.
- Plazos de entrega de los proveedores.
- Python con NumPy y pandas, y un equipo con Windows 11.
- En la nube (desde la versión 0.1.5): GitHub, Render, Vercel y Neon, en sus planes gratuitos.

**Supuestos (registrados y explícitos):**

| Supuesto | Por qué importa | Estado |
|---|---|---|
| Un día sin movimientos registrados equivale a cero ventas | Define cómo se rellena la serie diaria | Supuesto de registro completo; debe confirmarse con datos reales |
| Un solo almacén por producto en los datos de entrenamiento | La unidad de decisión es el SKU | Supuesto de las fuentes |
| La venta registrada aproxima la demanda | Es lo que el modelo aprende | Falla en los días sin stock (venta censurada) |
| El pedido llega el día del plazo del proveedor | Cambia mucho el servicio simulado | **Confirmado por el usuario el 04/12/2026** |
| Se pide al proveedor cada 3 a 5 días | Define la política de revisión | **Confirmado por el usuario el 04/12/2026** |

**Restricciones:**
- Los datos son sintéticos: no se puede afirmar un beneficio económico real.
- 150 días no alcanzan para estudiar la estacionalidad anual.
- No hay costos acordados de faltante ni de exceso de inventario.
- El alcance excluye, por decisión del usuario, el escaneo exterior, la inspección visual, las flotas y el seguimiento de conductores.

**Riesgos y cómo se mitigan:**

| Riesgo | Mitigación |
|---|---|
| Fuga de información (usar el futuro para pronosticar) | Variables solo con días anteriores; partición temporal; pruebas automáticas |
| Sobreajuste al elegir el modelo | Protocolos fijados antes de ver los resultados; test que se usa una sola vez; confirmación con datos nuevos |
| Presentar resultados sintéticos como reales | Aviso visible en la app y en todos los informes |
| Pedidos insuficientes | Stock de seguridad y objetivo de servicio por producto |
| Acceso indebido a la aplicación publicada | Inicio de sesión con roles y registro de accesos (versión 0.3.0) |

**Costos y beneficios:** no hay costos reales de faltante ni de inventario. En su lugar se usa la **curva servicio-inventario** (fase 7 de la evaluación), que muestra cuánto inventario cuesta cada nivel de servicio. El beneficio económico **no se mide ni se afirma**.

## 6. Objetivos de minería de datos y criterios de éxito

| Objetivo de minería de datos | Criterio de éxito técnico |
|---|---|
| Pronosticar la venta diaria por SKU a 30 días | Menor error que la referencia simple (promedio de 28 días) en un período no usado para ajustar |
| Estimar el consumo durante el plazo del proveedor | MAE en plazo menor que la referencia, con al menos **5 % de mejora** y evidencia estadística (regla fijada antes de evaluar) |
| Proponer una política de pedido | **90 % de tasa de servicio en cada producto** (unidades vendidas / demandadas), con pedidos cada 3–5 días |
| Mantener la paridad entre el entrenamiento y la aplicación | La app reproduce las métricas publicadas (pruebas de consistencia) |

**Tasa de servicio:** la proporción de las unidades que los clientes quisieron comprar que sí se pudo vender. Se exige **en cada producto**, no en promedio, para que ningún producto quede desatendido.

**Criterio de éxito del negocio (pendiente):** se definirá en un piloto con datos reales: reducción de agotamientos o de inventario frente a la operación actual, con costos acordados.

## 7. Plan del proyecto

| Etapa | Fase CRISP-DM | Resultado | Informe |
|---|---|---|---|
| 1 | Comprensión del negocio | Objetivos, supuestos y criterios | Este informe |
| 2 | Comprensión de los datos | Fuentes, perfil y calidad | Informe 02 |
| 3 | Preparación de los datos | Serie diaria, variables y particiones | Informe 03 |
| 4 | Modelado | Ridge, árbol y bosque frente a la referencia | Informe 04 |
| 5 | Evaluación | Validación, test, fases 6 a 10 y política 1,25 | Informe 05 |
| 6 | Despliegue | Aplicación local y en la nube, con monitoreo | Informe 06 |

La aplicación se construyó en paralelo con cascada (informes 07 a 09). CRISP-DM es **iterativo**: cuando la evaluación reveló que el supuesto de llegada del pedido era incorrecto, se volvió a esta fase para confirmarlo con el usuario (04/12/2026).

## 8. Alcance vigente

| Incluido | Excluido |
|---|---|
| Pronóstico de ventas registradas y de consumo por producto | Escaneo exterior e inspección visual de paquetes |
| Sugerencia de pedido revisable por una persona | Compras automáticas |
| Fecha condicional de agotamiento | Gestión de flotas, rutas y seguimiento de conductores |
| Control y auditoría de **almacenes ficticios** (ampliación del 05/12/2026) | Modelos de imágenes o cámaras |
| Acceso con roles, respaldo y despliegue en la nube | Integración con sistemas reales de la empresa (pendiente de un piloto) |

## 9. Decisiones de la fase

1. **Unidad de decisión:** un producto (SKU) en un día.
2. **Usuario principal:** el encargado de inventario. La app sugiere y la persona decide.
3. **Objetivo de servicio:** 90 % en cada producto (acordado el 04/12/2026).
4. **Supuestos operativos:** pedidos cada 3 a 5 días; llegada el día del plazo (acordados el 04/12/2026).
5. **Ampliación del alcance:** auditoría de almacenes ficticios (pedida por el usuario el 05/12/2026). No cambia los datos de entrenamiento, los modelos ni su evaluación.

## 10. Pendientes para cerrar la fase con una empresa real

- Costos de faltante y de mantener inventario.
- Tolerancia de error aceptable por categoría.
- Restricciones de capacidad, lote mínimo y calendario de entregas.
- Criterios de aceptación del piloto, firmados por el responsable del inventario.

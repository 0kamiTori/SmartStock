# Guion de sustentación — SmartStock AI (versión 0.3.0)

*Grupo D192P · Julian Hernando Perez Villamizar · John Eduardo Ortiz Castellanos · Juan David Paredes Cubides · 05/12/2026*

**Duración:** unos 15 minutos de exposición, más las preguntas. Cada integrante tiene un bloque de unos 5 minutos.

| Bloque | Quién | Tiempo | Tema |
|---|---|---|---|
| 1 | **Julian Hernando Perez Villamizar** | 0:00–4:30 | Problema, alcance, metodología y datos (CRISP-DM fases 1–3) |
| 2 | **John Eduardo Ortiz Castellanos** | 4:30–9:30 | Modelado, evaluación y política de reposición (CRISP-DM fases 4–5) |
| 3 | **Juan David Paredes Cubides** | 9:30–15:00 | La aplicación: desarrollo, pruebas y despliegue (cascada y CRISP-DM fase 6), con demostración en vivo |
| Cierre | Julian | 15:00–15:30 | Conclusiones y limitaciones |

**Presentación:** `docs/SmartStock_AI_Presentacion_Sustentacion.pptx` (30 diapositivas). Cada diapositiva tiene una frase explicativa debajo del título que sirve de apoyo para hablar. Las notas del orador dicen quién la presenta, qué decir y de dónde sale cada cifra. La versión anterior (`docs/SmartStock_AI_Presentacion_v0.3.0.pptx`) se conserva.

| Diapositivas | Sección | Quién |
|---|---|---|
| 1–9 | Portada, agenda, problema, qué hace la app, metodologías y fases 1 a 3 (negocio, datos, preparación y partición) | Julian |
| 10–16 | Fases 4 y 5: métodos, cómo medimos el error, resultado central, período nuevo, stock de seguridad, política 1,25 y mejoras rechazadas | John |
| 17–22 | La aplicación: seguimiento del error, auditoría, roles, comprobaciones, nube y capturas; luego la demostración en vivo | Juan David |
| 23–24 | Conclusiones, límites, siguiente paso y preguntas | Julian |
| 25–30 | Anexo para preguntas: configuración de modelos, tres cortes, test original, ocho métodos, agotamiento y glosario | Quien responda (sobre todo John) |

## 0. Preparación (30 minutos antes)

1. **Despertar Render:** abrir https://smartstock-ai-tvbw.onrender.com. El plan gratuito se duerme y la primera carga tarda cerca de un minuto.
2. Abrir también https://smart-stock-teto14.vercel.app, por si Render falla.
3. Tener a mano las cuatro cuentas de la nube, entregadas por el chat y **no** escritas en ningún archivo:

   | Usuario | Rol |
   |---|---|
   | `jurado` | consulta |
   | `auditor` | auditor |
   | `aprobador` | aprobador |
   | `supervisor` | aprobador (segundo aprobador, para mostrar la separación de funciones) |

4. **Plan B local**, si no hay internet:
   ```
   set SMARTSTOCK_DEMO_USERS=1
   .venv\Scripts\python app.py
   ```
   Luego abrir http://127.0.0.1:8765 con los usuarios de demostración (`consulta`, `auditor`, `aprobador`; contraseñas en `auth.py`).
5. Probar antes: `tests.py`, `tests_consistencia.py`, `tests_almacenes.py` y `tests_seguridad.py`. Deben pasar 43 de 43.
6. Tener abiertos `docs/capturas/`, por si falla la red, y `docs/evidencias/prueba_restauracion_2026-12-05.json`.

## Bloque 1 — Julian Hernando Perez Villamizar (≈ 4,5 min)

### 1.1 Presentación y problema (1 min)

> "Buenos días. Somos el grupo D192P: John Eduardo Ortiz Castellanos, Juan David Paredes Cubides y yo, Julian Hernando Perez Villamizar. Presentamos **SmartStock AI**, una aplicación que pronostica las ventas registradas y el consumo de inventario de cada producto, sugiere cuánto pedir al proveedor y, además, permite auditar el inventario de almacenes."
>
> "El problema que atacamos es el de un encargado de inventario que tiene que decidir cuánto pedir sin quedarse sin producto y sin llenar la bodega. La app **no** compra sola: sugiere, y una persona decide."

### 1.2 Alcance (1 min)

- **Sí incluye:**
  - predicción de ventas registradas y de consumo;
  - apoyo a la reposición;
  - control y auditoría de **almacenes ficticios**.
- **No incluye:** escaneo exterior, inspección visual, flotas ni seguimiento de conductores. Se excluyeron a propósito.
- **Advertencia desde el principio:** los datos son **sintéticos**. Lo que demostramos es un procedimiento completo y verificable, no un beneficio económico medido.

### 1.3 Metodología (1 min)

> "Usamos dos metodologías que se complementan. **CRISP-DM** para el módulo de inteligencia artificial: negocio, datos, preparación, modelado, evaluación y despliegue. Y **cascada** para la aplicación: requisitos, diseño, desarrollo, pruebas y despliegue. Cada fase deja un informe; hay seis en total."

### 1.4 Negocio y datos (1,5 min)

- **Objetivo acordado:** 90 % de tasa de servicio **en cada producto** (unidades vendidas / unidades pedidas por los clientes). Pedidos al proveedor cada 3 a 5 días. El pedido llega el día del plazo.
- **Datos:**
  - 12 productos y 150 días (13/05 a 09/10/2026);
  - 1.997 movimientos;
  - un catálogo con costo y stock de seguridad, y los plazos de los proveedores.
- **Preparación:**
  - rezagos de 1, 7, 14 y 28 días;
  - medias de 7 y 28 días;
  - frecuencia de venta y calendario.

  Solo se usa historia **anterior** al día que se pronostica, para que el modelo no "vea el futuro".
- **Matiz importante:** cuando un producto se agota, la venta registrada es menor que la demanda real. Se llama *venta censurada*, y la tratamos aparte.

> "Ahora John explica qué modelos construimos y cómo los evaluamos."

## Bloque 2 — John Eduardo Ortiz Castellanos (≈ 5 min)

### 2.1 Modelos (1,5 min)

> "Comparamos cuatro métodos. La referencia es el **promedio de los últimos 28 días**. Contra ella probamos tres modelos aprendidos: **Ridge**, una regresión lineal con penalización; un **árbol de regresión**; y un **bosque aleatorio** de 80 árboles."

- Pronostican 30 días de forma **recursiva**: la predicción de hoy alimenta los rezagos de mañana.
- Los modelos se guardan en JSON con su huella SHA-256 y se ejecutan sin scikit-learn.
- **Reproducibilidad (dato nuevo):** volvimos a entrenar desde cero en una carpeta aparte. El árbol y el bosque salieron **idénticos byte a byte**, con el mismo SHA-256, y todas las métricas coinciden en todos los decimales.

### 2.2 Resultado clave (1,5 min)

> "El bosque es el más preciso **día a día**, con un MAE de 4,87 unidades. Pero para reponer no importa el día a día: importa cuánto se consume **durante el plazo** del proveedor. En esa métrica gana el promedio de 28 días: 11,26 frente a 14,51 del bosque."

- Se debe a que los modelos recursivos acumulan su propio error.
- La regla de decisión se fijó **antes** de ver los resultados: exigía mejorar al menos 5 %, con evidencia estadística, y ningún modelo la cumplió.
- **Por eso la app recomienda el promedio de 28 días para reponer.** Los otros métodos siguen disponibles para comparar.

### 2.3 Evaluación con datos nuevos y política (2 min)

1. **Fase 6:** en un período sintético nuevo (3 escenarios × 30 réplicas), ningún modelo superó al promedio.
2. **Fase 7:** el **stock de seguridad** pesa más que el método de pronóstico en el servicio logrado.
3. **Fases 8–9:** con pedidos cada 3 a 5 días, hace falta **1,25 × el stock de seguridad** del catálogo para que **cada** producto llegue al 90 %. Se confirmó con semillas nuevas: el mínimo por producto fue 96 % y, en la segunda confirmación, 95,3 %.
4. **Fase 10:** tres mejoras parecían ahorrar entre 15 % y 40 % de inventario. Con datos nuevos, SKU-1007 bajó a 87,8 %. **No se adoptaron.** Así controlamos el sobreajuste.

> "El test original ya se había usado una vez y no lo reutilizamos para elegir modelos. Juan David les muestra ahora la aplicación funcionando."

## Bloque 3 — Juan David Paredes Cubides (≈ 5,5 min, con demostración)

### 3.1 Arquitectura y despliegue (1 min)

> "La aplicación está escrita en Python, con el servidor de la biblioteca estándar, y tiene cinco módulos: `core` para los pronósticos, `almacenes` para las auditorías, `auth` para el acceso, `respaldo` para las copias de seguridad, y `app` para las rutas. Está publicada en **Render** y en **Vercel**, y las dos usan la misma base PostgreSQL en **Neon**. Cada cambio en GitHub se publica solo en ambas."

### 3.2 Demostración en vivo (3,5 min)

| Paso | En pantalla | Qué decir |
|---|---|---|
| 1 | Abrir Render: aparece **Iniciar sesión** | "Desde la versión 0.3.0 nada se ve sin iniciar sesión. Hay tres roles: consulta, auditor y aprobador." |
| 2 | Entrar como `jurado` (consulta). Producto SKU-1010, promedio de 28 días → **Generar** | Leer el consumo en plazo, "stock de seguridad 193,75 (1,25 × 155)" y el pedido sugerido. "La sugerencia requiere revisión humana." |
| 3 | Cambiar a **Bosque aleatorio** y poner 100 en recepciones pendientes | "El patrón semanal cambia y el pedido baja: se descuenta lo que ya viene en camino." |
| 4 | **Calcular seguimiento** | "Con los 55 días posteriores, el promedio tiene el menor error en plazo: 13,9 unidades (WAPE 14,6 %)." |
| 5 | Pestaña **Almacenes y auditoría**: señalar que no aparece el formulario de auditoría | "La cuenta de consulta no puede auditar; el servidor también lo bloquea, con un 403." |
| 6 | Cerrar sesión y entrar como `auditor`. Nueva auditoría en Girón, clase A, a ciegas → **Simular conteo** | "Conteo cíclico: los productos A se cuentan cada 30 días. A ciegas, el auditor no ve la cantidad del sistema, para no sesgarse." |
| 7 | Mostrar que el auditor no tiene el botón de cerrar | "Separación de funciones: quien cuenta no aprueba." |
| 8 | Entrar como `aprobador` **en Vercel**, abrir la misma auditoría y cerrarla con ajustes | "Es la misma base: lo creado en Render se cierra en Vercel. Se calcula el **IRA**, la exactitud del inventario, y los ajustes quedan en el kárdex." |
| 9 | **Verificar integridad** | "Cada cierre lleva una huella SHA-256 encadenada con la anterior. Si alguien cambia un número, la cadena se rompe." |
| 10 | **Seguridad y respaldo** → ver accesos | "Queda el registro de accesos. El respaldo se probó restaurando los datos reales de Neon en dos bases vacías, y el resultado fue idéntico." |

### 3.3 Pruebas (1 min)

- **43 pruebas automáticas** en 4 suites, todas aprobadas:
  - funcionales (16);
  - de consistencia con el entrenamiento (3);
  - de almacenes (14);
  - de seguridad y respaldo (10).
- Además, verificación en la nube y con PostgreSQL.
- **Un defecto real encontrado por las pruebas:** los intentos fallidos no se contaban porque la transacción se deshacía. Se corrigió antes de publicar.

> "Le devuelvo la palabra a Julian para cerrar."

## Cierre — Julian (≈ 30 s)

> "En resumen:
> - un procedimiento completo, de los datos a una aplicación en la nube con acceso por roles, auditoría y respaldo;
> - decisiones tomadas con reglas fijadas antes de ver los resultados;
> - entrenamiento reproducible.
>
> Las limitaciones: los datos son sintéticos y no medimos ningún beneficio económico. El siguiente paso es un piloto con ventas reales. Muchas gracias; quedamos atentos a sus preguntas."

## Reparto de preguntas

| Tema de la pregunta | Responde primero | Apoya |
|---|---|---|
| Negocio, alcance, datos, CRISP-DM, ética, limitaciones | Julian | John |
| Modelos, métricas, sobreajuste, 1,25, reproducibilidad | John | Julian |
| Aplicación, arquitectura, seguridad, auditorías, nube, pruebas, cascada | Juan David | John |

Las preguntas probables y sus respuestas están en `docs/sustentacion/S2_Preguntas_probables_del_profesor.md`.

## Si algo falla en vivo

- **Render tarda:** usar Vercel (misma base y mismas cuentas).
- **Sin internet:** usar el plan B local (paso 0.4) o las capturas de `docs/capturas/`.
- **Cuenta bloqueada** por 5 intentos fallidos: esperar 5 minutos o usar `supervisor`.
- En cualquier caso: "Este flujo está cubierto por las pruebas automáticas", y mostrar la terminal con 43/43.

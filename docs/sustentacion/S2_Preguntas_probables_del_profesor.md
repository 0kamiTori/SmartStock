# Preguntas probables del profesor y cómo responderlas

*Grupo D192P · Julian Hernando Perez Villamizar · John Eduardo Ortiz Castellanos · Juan David Paredes Cubides · SmartStock AI 0.3.0 · 05/12/2026*

Cada pregunta indica quién responde primero: **J** = Julian, **Jo** = John, **JD** = Juan David. Las respuestas son la idea central; se dicen con palabras propias, no de memoria.

## 1. Negocio, alcance y metodología

**1. ¿Qué problema resuelve la aplicación y para quién?** (J)
Ayuda al encargado de inventario a decidir cuánto pedir. Pronostica el consumo de cada producto durante el plazo del proveedor y sugiere una cantidad que cumpla el 90 % de servicio. Además, permite auditar el inventario de los almacenes. No compra sola: una persona decide.

**2. ¿Por qué el alcance no incluye inspección visual, flotas ni conductores?** (J)
Se acotó a propósito a lo que se podía construir y verificar con los datos disponibles: ventas, consumo, reposición y control de inventario. Esas otras funciones necesitarían otros datos (imágenes, GPS) y otro proyecto.

**3. ¿Por qué usaron CRISP-DM y además cascada?** (J)
CRISP-DM es la metodología estándar para proyectos de datos: es iterativa y gira alrededor del modelo. La aplicación tenía requisitos claros y estables, así que encajaba en cascada: requisitos, diseño, desarrollo, pruebas y despliegue. Se complementan: CRISP-DM decide *qué* modelo y política usar; cascada construye el software que los usa.

**4. ¿Qué es la tasa de servicio del 90 %?** (J)
Es la proporción de unidades pedidas por los clientes que sí se pudieron vender. Se exige **en cada producto**, no en el promedio, para que ningún producto quede desatendido.

**5. ¿Qué beneficio económico tiene?** (J)
No está medido y no lo afirmamos. Para medirlo hacen falta los costos reales de faltante y de mantener inventario, y un piloto comparado con la operación actual. Lo que sí mostramos es la curva servicio-inventario (fase 7): cuánto inventario cuesta cada nivel de servicio.

**6. ¿Qué harían para pasar a una empresa real?** (J)
- Importar ventas reales, con registro de días sin stock.
- Usar el seguimiento como evaluación independiente.
- Reentrenar con un protocolo nuevo tras 8–12 semanas.
- Acordar costos.
- Añadir doble factor y respaldos programados.
- Comparar con la operación actual.

## 2. Datos y preparación

**7. ¿Los datos son reales?** (J)
No. Son sintéticos: 12 productos y 150 días. El generador se calibró solo con el período de diseño, así que no "vio" el período de prueba. Demostramos el procedimiento; con datos reales se repite igual.

**8. ¿Qué es la fuga de información y cómo la evitaron?** (J/Jo)
Es usar, sin querer, datos del futuro para pronosticar, lo que da resultados falsamente buenos. La evitamos así:
- Todas las variables usan solo días **anteriores** al pronosticado.
- Después del origen, los rezagos se llenan con predicciones, nunca con ventas reales.
- Hay pruebas automáticas que lo comprueban.

**9. ¿Qué variables usa el modelo?** (Jo)
- Rezagos de 1, 7, 14 y 28 días.
- Medias de 7 y 28 días y la desviación de 14 días.
- La frecuencia de venta en 28 días y el tiempo sin venta.
- El calendario (día de la semana) y el producto codificado.

**10. ¿Qué pasa con los días sin stock?** (J)
Ese día la venta registrada es menor que la demanda real: es una *venta censurada*. El seguimiento excluye esas ventanas, y las simulaciones modelan las ventas perdidas.

**11. ¿Qué validaciones tiene la importación de datos?** (JD)
- Columnas obligatorias.
- Fechas consecutivas y sin duplicados; no se reescribe el pasado.
- Cantidades finitas y no negativas.
- Solo SKU conocidos.
- Es atómica: si una fila falla, no se guarda nada, y el mensaje indica la línea.

## 3. Modelado

**12. ¿Qué modelos usaron y por qué esos?** (Jo)
- Promedio de 28 días como referencia simple.
- Ridge: lineal y regularizado, para que no se sobreajuste.
- Árbol de regresión: no lineal y fácil de interpretar.
- Bosque aleatorio de 80 árboles: un conjunto que reduce la varianza del árbol.

Van de lo simple a lo complejo, para ver si la complejidad paga.

**13. ¿Qué es un pronóstico recursivo?** (Jo)
Para pronosticar 30 días, la predicción de mañana se usa como dato para pasado mañana, y así sucesivamente. Su desventaja es que el error se acumula.

**14. ¿Qué significan MAE, RMSE y WAPE?** (Jo)
- **MAE:** error absoluto medio, en unidades.
- **RMSE:** raíz del error cuadrático medio; castiga más los errores grandes.
- **WAPE:** error absoluto total dividido por las ventas totales; es un porcentaje comparable entre productos.

**15. Si el bosque tiene menor error diario, ¿por qué recomiendan el promedio de 28 días?** (Jo)
Para reponer importa el consumo **acumulado durante el plazo**, no el error de cada día. En esa métrica gana el promedio: 11,26 frente a 14,51 del bosque en validación, y 13,9 frente a 15,3 en el seguimiento. Los modelos recursivos acumulan error. La regla fijada antes exigía al menos 5 % de mejora con evidencia clara, y ninguno la cumplió.

**16. ¿Por qué no reentrenaron con los datos nuevos?** (Jo)
Porque son sintéticos: reentrenar solo ajustaría el modelo al generador. Además, el test original ya se usó una vez (para comparar SBA con el promedio) y no puede volver a usarse para elegir. Reentrenar tiene sentido con datos reales y un protocolo fijado antes.

**17. ¿Es reproducible el entrenamiento?** (Jo)
Sí. Lo volvimos a ejecutar desde cero en una carpeta aparte: el árbol y el bosque salieron idénticos byte a byte (mismo SHA-256) y las métricas coinciden en todos los decimales. Se puede, porque la semilla, los datos y el protocolo están fijados.

**18. ¿Qué hiperparámetros tienen?** (Jo)
- Ridge: alpha 10.
- Árbol: profundidad 5 y hojas de al menos 10.
- Bosque: 80 árboles, profundidad 7, hojas de al menos 8, 4 variables por división y semilla 42.

## 4. Evaluación y política de reposición

**19. ¿De dónde sale el 1,25?** (Jo)
De simular día a día la fórmula de la app con la demanda sintética:
- pedidos cada 3, 4, 5 o 3–5 días al azar;
- llegada el día del plazo;
- ventas perdidas si se agota.

Es el menor multiplicador con el que los 12 productos superan el 90 % en todos los escenarios. Se confirmó dos veces con semillas nuevas: mínimos de 96 % y 95,3 %.

**20. ¿Qué es el sobreajuste y cómo lo controlaron?** (Jo)
Es ajustar algo tan bien a los datos usados para elegirlo que deja de funcionar con datos nuevos. Lo controlamos de tres formas: protocolos fijados antes de ver los resultados, un test que no se reutiliza y una etapa de **confirmación** con datos nuevos. Ejemplo: en la fase 10, tres mejoras ahorraban 15–40 % de inventario, pero con datos nuevos SKU-1007 bajó a 87,8 %, y se rechazaron.

**21. ¿Por qué el stock de seguridad importa más que el modelo?** (Jo)
En la fase 7, cambiar el multiplicador del stock de seguridad movía el servicio mucho más que cambiar de método de pronóstico. El colchón cubre la incertidumbre; mejorar un poco el pronóstico la reduce solo un poco.

**22. ¿Qué es la "huella" SHA-256 del protocolo?** (Jo)
Es un resumen criptográfico del archivo del protocolo. Si alguien lo cambiara después de ver los resultados, la huella sería otra. Demuestra que las reglas se fijaron antes.

**23. ¿Un único 1,25 para todos los productos es lo óptimo?** (Jo)
No necesariamente: sobreprotege a los productos de mucha venta. Se buscaron ajustes por producto (fase 10), pero no se sostuvieron con datos nuevos. Con costos reales se podría optimizar por producto.

## 5. Aplicación, arquitectura y auditoría

**24. ¿Cómo está construida la aplicación?** (JD)
- **Backend:** Python con el servidor de la biblioteca estándar y cinco módulos: `core` (pronósticos), `almacenes` (auditorías), `auth` (acceso), `respaldo` y `app` (rutas).
- **Frontend:** una página HTML con JavaScript.
- **Base:** SQLite en local y PostgreSQL en Neon en la nube, con un adaptador que traduce el SQL.

**25. ¿Por qué no usaron un framework como Django o Flask?** (JD)
Para tener cero dependencias web y que fuera fácil de ejecutar y revisar. La lógica es pequeña. Como desventaja, cosas como el manejo de sesiones se programaron a mano, con pruebas.

**26. ¿Qué es una auditoría por conteo cíclico?** (JD)
En vez de contar todo el almacén una vez al año, se cuentan partes de forma frecuente. Los productos más importantes (clase A) se cuentan más seguido: cada 30 días; los B, cada 90; los C, cada 180.

**27. ¿Qué es la clasificación ABC?** (JD)
Es un Pareto por valor consumido (ventas × costo) en los últimos 90 días. Los productos que suman el 80 % del valor son A, hasta el 95 % son B, y el resto son C.

**28. ¿Qué es el IRA?** (JD)
*Inventory Record Accuracy*, la exactitud del registro de inventario: el porcentaje de líneas contadas cuya diferencia con el sistema está dentro de la tolerancia. También se informa la exactitud en valor.

**29. ¿Qué es el conteo a ciegas?** (JD)
El auditor no ve la cantidad del sistema mientras cuenta, para no dejarse influir. Se revela al cerrar.

**30. ¿Qué es la cadena de huellas y qué protege?** (JD)
Cada auditoría cerrada guarda un SHA-256 de su contenido más el de la anterior, como una cadena. Si alguien cambia un dato después, la verificación lo detecta. **Limitación:** quien controle toda la base podría recalcular la cadena entera. Detecta alteraciones, no las impide.

**31. ¿Los ajustes de la auditoría cambian los pronósticos?** (JD)
No. Cambian el stock por ubicación y quedan en el kárdex. El histórico de ventas, con el que se pronostica, no se toca. Hay una prueba que lo verifica.

**32. ¿Por qué los almacenes son ficticios?** (J/JD)
Porque no hay una bodega real. Se construyeron repartiendo el stock del histórico (50/30/20 %), y la conciliación muestra que suman exactamente lo mismo.

## 6. Seguridad

**33. ¿Cómo guardan las contraseñas?** (JD)
Nunca en claro. Se guardan con PBKDF2-HMAC-SHA256, con 240.000 iteraciones y una sal aleatoria por usuario. Las iteraciones hacen lenta la fuerza bruta, y la sal impide comparar hashes entre usuarios.

**34. ¿Cómo funciona la sesión?** (JD)
- Al iniciar sesión se crea un token aleatorio de 256 bits.
- Va en una cookie **HttpOnly** (JavaScript no la lee), **SameSite=Strict** (no viaja desde otros sitios, lo que protege de CSRF) y **Secure** (solo por HTTPS).
- En la base solo se guarda el hash del token.
- La sesión dura 8 horas.

**35. ¿Qué pasa si alguien prueba muchas contraseñas?** (JD)
Tras 5 fallos seguidos, la cuenta se bloquea 5 minutos, incluso si después pone la clave correcta. Todo queda en el registro de accesos. Las pruebas encontraron un defecto (los fallos no se guardaban), y se corrigió antes de publicar.

**36. ¿Qué es la separación de funciones?** (JD)
Quien crea y cuenta una auditoría no puede aprobarla. Es un control interno clásico, para que una sola persona no pueda ocultar una diferencia. Se valida en el servidor, no solo en la pantalla.

**37. ¿Qué pasa si alguien llama a la API sin la interfaz?** (JD)
Sin sesión recibe 401, y con un rol insuficiente, 403. Los permisos se comprueban en el servidor en cada ruta. Además se validan las cabeceras Host y Origin.

**38. ¿Dónde está la contraseña de la base de datos?** (JD)
Solo en variables de entorno de Render y Vercel, nunca en el repositorio, que es público. Tras la sustentación se recomienda cambiarla.

## 7. Despliegue, respaldo y pruebas

**39. ¿Cómo funciona el despliegue?** (JD)
El código está en GitHub. Cada cambio en `main` se publica solo en Render (un servidor) y en Vercel (una función). Las dos usan la misma base PostgreSQL en Neon, así que lo que se hace en una se ve en la otra.

**40. ¿Cómo saben que el respaldo sirve?** (JD)
Porque lo **probamos restaurando**: exportamos los datos reales de Neon y los restauramos en una base PostgreSQL vacía y en una SQLite vacía. Todas las tablas salieron idénticas, comparando su SHA-256; la cadena de auditorías quedó íntegra y el seguimiento dio igual. La restauración nunca sobrescribe una base con datos.

**41. ¿Qué pruebas tienen?** (JD)
43 pruebas automáticas en 4 suites:
- funcionales (16);
- de consistencia con el entrenamiento (3);
- de almacenes (14);
- de seguridad y respaldo (10).

Además, pruebas en PostgreSQL, en la nube y visuales. Las pruebas verifican el software, no el beneficio del negocio.

**42. ¿Qué es la prueba de paridad?** (Jo)
Comprueba que la app calcula exactamente lo mismo que el entrenamiento: las variables en 1.095 filas, las métricas con 9 decimales y el pronóstico recursivo. Así sabemos que el modelo desplegado es el evaluado.

**43. ¿Cómo vuelven atrás si una versión falla?** (JD)
Cada versión tiene una etiqueta de git y una copia en `versiones_previas/`. Se publica la etiqueta anterior y las dos plataformas se actualizan. Los datos se recuperan con el respaldo o con la restauración a un instante pasado de Neon.

**44. ¿Qué limitaciones reconocen?** (J)
- Los datos son sintéticos y los almacenes, ficticios.
- No se midió ningún beneficio económico.
- Un único 1,25 para todos los productos.
- Sin doble factor, sin recuperación de contraseña y sin límite de peticiones por IP.
- Respaldos manuales.
- El plan gratuito de Render se duerme.

## 8. Preguntas "trampa" y cómo no caer

| Si preguntan… | No respondan… | Respondan… |
|---|---|---|
| "¿Entonces su modelo de IA no sirve?" | "No" | "Para reponer, el método más simple ganó con reglas fijadas antes. Lo valioso es el procedimiento que permite saberlo; con datos reales la conclusión podría cambiar y la app ya lo mediría." |
| "¿Cuánto ahorra?" | Un porcentaje inventado | "No está medido; harían falta costos reales y un piloto." |
| "¿Por qué no usaron deep learning?" | "No sabíamos" | "Con 150 días y 12 productos, modelos más complejos se sobreajustan; ya el bosque no superó a la referencia en plazo." |
| "¿Es segura para producción?" | "Sí" | "Tiene lo básico bien hecho y probado; para producción faltan el doble factor, el límite de peticiones y los respaldos programados." |

# Cascada · Fase 4: Informe de pruebas

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides · Versión del proyecto 0.3.0 · 05/12/2026*

## 1. Propósito y estrategia

Este informe verifica dos cosas: que la aplicación cumple los requisitos y que el módulo de IA calcula lo mismo en la app que en el entrenamiento. La estrategia combina varios niveles:

| Nivel | Qué verifica | Herramienta |
|---|---|---|
| Unitario y de integración | Inferencia, pedido, importación, persistencia, validación | `tests.py` |
| Consistencia del modelo | Paridad entre entrenamiento y aplicación; métricas publicadas | `tests_consistencia.py` |
| Almacenes y auditorías | Siembra, ABC, conteo a ciegas, IRA, ajustes, cadena de huellas | `tests_almacenes.py` |
| Seguridad y respaldo | Contraseñas, sesiones, bloqueo, roles, separación de funciones, respaldo y restauración | `tests_seguridad.py` |
| HTTP | Rutas, códigos 401/403, cookies y cabeceras, con un servidor real en un puerto libre | Las cuatro suites |
| PostgreSQL | El mismo comportamiento con PostgreSQL 16 local | Script con `pgserver` |
| Reproducción | Volver a entrenar da los mismos modelos | `training/reproduccion_2026-12-05/` |
| Restauración real | El respaldo de Neon se restaura idéntico | `docs/evidencias/` |
| En la nube | Acceso, roles y auditoría en Render y Vercel | Script HTTP contra las URL públicas |
| Visual | Pantallas con los tres roles | Chrome DevTools |

Las pruebas automáticas usan una **copia temporal** de los datos: nunca tocan la base del usuario.

## 2. Entorno de pruebas

Windows 11, Python 3.12.16, NumPy 2.3.5, pandas 3.0.1 y psycopg 3.3.9. Última ejecución completa: 05/12/2026.

## 3. Casos de prueba automatizados

### 3.1 `tests.py` (16 pruebas)

Cubre los productos y los 4 métodos (valores finitos y no negativos), el promedio fijo y el historial de solo agregar. También:
- las recepciones pendientes y el multiplicador 1,25 en los 12 SKU;
- el seguimiento sin fuga de información;
- la importación y el rechazo atómico de entradas inválidas (NaN, fechas repetidas, SKU desconocidos, tipos incorrectos);
- las predicciones de control con 8 decimales;
- las rutas HTTP: Host ajeno da 403 y Origin ajeno da 403.

Desde la 0.3.0, las pruebas HTTP inician sesión antes de llamar a la API. **16/16 pasan.**

### 3.2 `tests_consistencia.py` (3 pruebas)

| # | Prueba | Qué comprueba | Resultado |
|---:|---|---|---|
| 1 | `test_variables_coinciden_con_preparacion` | Las variables de la app coinciden con las del entrenamiento en 1.095 filas (diferencia < 10⁻⁶) | Pasa |
| 2 | `test_metricas_publicadas_se_reproducen` | MAE y RMSE de validación iguales a `data/metrics.json` con 9 decimales | Pasa |
| 3 | `test_pronostico_recursivo_igual_al_entrenamiento` | El pronóstico recursivo de la app es idéntico al del entrenamiento | Pasa |

### 3.3 `tests_almacenes.py` (14 pruebas)

| # | Prueba | Qué comprueba | Resultado |
|---:|---|---|---|
| 1 | `test_seed_matches_history` | Los 3 almacenes suman exactamente el stock del histórico (conciliación en 0) | Pasa |
| 2 | `test_seed_runs_once` | Los almacenes no se duplican al reiniciar | Pasa |
| 3 | `test_abc_classes` | La clasificación ABC asigna A al producto de mayor valor consumido | Pasa |
| 4 | `test_blind_audit_hides_system_until_close` | En el conteo a ciegas, la cantidad del sistema no se muestra hasta cerrar | Pasa |
| 5 | `test_one_open_audit_per_warehouse` | Solo una auditoría abierta por almacén | Pasa |
| 6 | `test_validation` | Rechaza alcances, tolerancias, cantidades y ubicaciones inválidas | Pasa |
| 7 | `test_ira_value_and_tolerance` | El IRA, los faltantes en valor y las mayores diferencias se calculan bien | Pasa |
| 8 | `test_adjustments_update_bins_not_history` | Los ajustes cambian las ubicaciones, no el histórico ni el pronóstico | Pasa |
| 9 | `test_close_without_adjustments_keeps_bins` | Cerrar sin ajustes no cambia el stock | Pasa |
| 10 | `test_simulation_is_reproducible` | El conteo simulado de demostración es reproducible | Pasa |
| 11 | `test_hash_chain_detects_tampering` | Si se altera una auditoría cerrada, la cadena lo detecta | Pasa |
| 12 | `test_void_and_closed_is_frozen` | Una auditoría anulada o cerrada no se puede modificar | Pasa |
| 13 | `test_scope_filters` | El alcance por clase o categoría filtra bien | Pasa |
| 14 | `test_http_routes` | Rutas por HTTP; el auditor no puede cerrar (403) y un aprobador distinto sí | Pasa |

### 3.4 `tests_seguridad.py` (10 pruebas, nuevas en 0.3.0)

| # | Prueba | Qué comprueba | Resultado |
|---:|---|---|---|
| 1 | `test_password_never_stored_in_clear` | Solo se guarda el hash, con una sal distinta por usuario | Pasa |
| 2 | `test_login_and_wrong_password` | Acceso correcto; rechazo de clave mala o usuario inexistente; el token se guarda solo como hash | Pasa |
| 3 | `test_lockout_after_failed_attempts` | 5 fallos bloquean incluso con la clave buena; se desbloquea al vencer | Pasa |
| 4 | `test_session_expiry_and_logout` | La sesión vencida o cerrada ya no sirve | Pasa |
| 5 | `test_roles` | Consulta no puede hacer acciones de auditor; sin sesión, error | Pasa |
| 6 | `test_password_change_closes_sessions` | Cambiar la clave exige la actual, un mínimo de 10 caracteres y cierra las sesiones | Pasa |
| 7 | `test_separation_of_duties` | Quien crea una auditoría no puede cerrarla; otro aprobador sí, y la cadena sigue íntegra | Pasa |
| 8 | `test_events_logged` | El registro guarda los accesos y los fallos | Pasa |
| 9 | `test_backup_restore_roundtrip` | El respaldo se restaura idéntico; no sobrescribe y detecta alteraciones; la descarga no incluye usuarios | Pasa |
| 10 | `test_http_auth_and_roles` | 401 sin sesión; 403 por rol; cookie HttpOnly, SameSite=Strict y Secure en HTTPS; respaldo solo para aprobador; logout | Pasa |

**Resultado global: 43 de 43 pruebas pasan (16 + 3 + 14 + 10).**

## 4. Pruebas adicionales

| Prueba | Resultado |
|---|---|
| PostgreSQL 16 local: bloqueo, separación de funciones, cierre de auditoría y restauración PG→PG y PG→SQLite | Correcto; tablas idénticas por SHA-256; los id nuevos siguen después de los restaurados |
| **Restauración con los datos reales de Neon** (2.451 días, 48 ubicaciones, 1 auditoría, 4 usuarios) en PostgreSQL y SQLite vacíos | Tablas, cadena de auditorías, productos y seguimiento idénticos (11,7 s) |
| **Reproducción del entrenamiento** | Árbol y bosque idénticos byte a byte a `models/`; métricas iguales en todos los decimales |
| En la nube (Render y Vercel, misma base Neon) | Sin sesión: 401. Clave mala: 401. Cuenta de consulta: puede pronosticar pero no auditar ni respaldar (403). El auditor crea en Vercel y no puede cerrar (403). El aprobador cierra en Render. La cadena queda íntegra. El respaldo se descarga (108.986 bytes). Cookie Secure y HttpOnly. |
| Interfaz con los tres roles (Chrome) | Cada rol ve solo sus acciones; la cuenta de consulta no ve el formulario de auditoría; consola sin errores |
| Regresiones previas (0.1.1 a 0.1.3) | 48/48 combinaciones idénticas en cada cambio que no debía afectar la sugerencia |

Los datos de prueba creados en la nube (una auditoría y un escenario) se borraron después de la verificación.

## 5. Defectos encontrados y corregidos

| Defecto | Severidad | Versión corregida | Cómo se detectó |
|---|---|---|---|
| Un campo `csv` no textual producía error 500 | Media | 0.1.1 (ahora 400) | Prueba |
| `pending_receipts: true` se aceptaba como 1 | Media | 0.1.1 | Prueba |
| Las rutas GET no validaban la cabecera Host | Media (seguridad) | 0.1.1 | Prueba |
| Error 404 de `favicon.ico` en la consola | Baja | 0.1.4 | Revisión visual |
| Vercel respondía "Host no permitido" en su dominio de producción | Alta (servicio caído) | 0.1.6 | Verificación en la nube |
| **Los intentos fallidos de acceso no se guardaban**: el error se lanzaba dentro de la transacción, que se deshacía, y el bloqueo nunca se activaba | Alta (seguridad) | 0.3.0, antes de publicar | `test_lockout_after_failed_attempts` |
| La barra de usuario seguía visible tras cerrar sesión | Baja | 0.3.0 | Revisión visual |

## 6. Lo que no se probó

- Carga y concurrencia con muchos usuarios a la vez.
- Navegadores distintos de Chrome y Edge.
- Accesibilidad con lectores de pantalla.
- Cobertura de código medida con una herramienta.
- Pruebas de penetración formales.

## 7. Cómo ejecutar las pruebas

```
.venv\Scripts\python tests.py
.venv\Scripts\python tests_consistencia.py
.venv\Scripts\python tests_almacenes.py
.venv\Scripts\python tests_seguridad.py
```

## 8. Conclusión

La aplicación cumple los requisitos verificados, en local y en la nube. Los cálculos del módulo de IA en la app coinciden con los del entrenamiento, y el entrenamiento se puede reproducir. El respaldo se restaura sin pérdida. Los defectos encontrados se corrigieron y quedaron cubiertos por pruebas. Las pruebas verifican el **software**; no son evidencia de mejora del negocio.

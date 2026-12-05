# Cascada · Fase 5: Informe de despliegue

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides · Versión del proyecto 0.3.0 · 05/12/2026*

## 1. Propósito

Este informe describe cómo se instala, se publica, se opera y se mantiene SmartStock AI (versión 0.3.0), en local y en la nube, y qué falta para un piloto real.

## 2. Entornos de despliegue

| Entorno | Dónde | Base de datos | Cómo se publica |
|---|---|---|---|
| Local | Equipo Windows, `http://127.0.0.1:8765` | SQLite (`runtime/inventario.sqlite3`) | `python app.py` |
| Render | https://smartstock-ai-tvbw.onrender.com | PostgreSQL en Neon | Automático al subir a `main` (Blueprint `render.yaml`) |
| Vercel | https://smart-stock-teto14.vercel.app | PostgreSQL en Neon (la misma) | Automático al subir a `main` (`vercel.json`) |

| Elemento | Requisito |
|---|---|
| Python | 3.12 |
| Dependencias | `numpy==2.3.5`, `pandas==3.0.1`, `psycopg[binary]==3.3.9` (`requirements.txt`) |
| Variables en la nube | `DATABASE_URL` (secreta, fuera del repositorio), `SMARTSTOCK_SEED_DEMO=1`, `SMARTSTOCK_ALLOW_IMPORT=0`, `HOST=0.0.0.0` (Render) |
| Repositorio | https://github.com/0kamiTori/SmartStock (público; sin secretos) |

**Diagrama de despliegue:**
```
            GitHub (rama main, etiquetas v0.1.6 / v0.2.0 / v0.3.0)
                 │ despliegue automático
        ┌────────┴─────────┐
        ▼                  ▼
   Render (servidor)   Vercel (función WSGI)      ← HTTPS
        └────────┬─────────┘
                 ▼
     Neon PostgreSQL (us-east-2), una sola base compartida
```

**Plan gratuito de Render:** el servicio se duerme tras unos minutos sin uso, así que la primera visita puede tardar cerca de un minuto. Conviene abrirlo antes de la sustentación.

## 3. Contenido del paquete de entrega

| Carpeta o archivo | Contenido |
|---|---|
| `app.py`, `core.py`, `almacenes.py`, `auth.py`, `respaldo.py`, `static/` | Aplicación |
| `models/` | Modelos del módulo de IA (JSON) |
| `data/` | Catálogo, plazos, métricas, serie base, almacenes ficticios y datos de demostración |
| `tests*.py` | 4 suites de pruebas (43 pruebas) |
| `training/` | Preparación, entrenamiento, evaluaciones (fases 5 a 10) y reproducción |
| `docs/` | Informes, capturas, evidencias, presentación y guion |
| `render.yaml`, `vercel.json` | Configuración de la nube |
| `versiones_previas/` | Versiones anteriores para volver atrás |
| `MANIFEST_SHA256.csv` | Huella SHA-256 de cada archivo, para verificar la integridad |

## 4. Procedimiento de instalación local

1. Descomprimir y abrir una terminal en `SmartStock_AI_Inventario`.
2. Crear el entorno e instalar:
   ```
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```
3. Verificar con las 4 suites (43 pruebas):
   ```
   .venv\Scripts\python tests.py
   .venv\Scripts\python tests_consistencia.py
   .venv\Scripts\python tests_almacenes.py
   .venv\Scripts\python tests_seguridad.py
   ```
4. Crear las cuentas. Hay dos opciones:
   - Cuentas propias: `.venv\Scripts\python auth.py crear USUARIO "Nombre" ROL` (pide la contraseña sin mostrarla).
   - Solo para una demostración local: `set SMARTSTOCK_DEMO_USERS=1`, que crea `consulta`, `auditor` y `aprobador` con las contraseñas que figuran en `auth.py`.
5. Arrancar con `.venv\Scripts\python app.py` y abrir http://127.0.0.1:8765.

## 5. Procedimiento en la nube

1. Base: crear un proyecto en Neon y copiar la cadena de conexión.
2. Render: Blueprint desde el repositorio y definir `DATABASE_URL` en el panel.
3. Vercel: importar el repositorio y definir `DATABASE_URL`.
4. Al primer arranque, la app crea las tablas, el histórico de demostración y los almacenes.
5. Crear las cuentas desde un equipo con `DATABASE_URL` definida y `python auth.py crear …`.

**Nunca** se define `SMARTSTOCK_DEMO_USERS` en la nube. El detalle está en `DESPLIEGUE.md`.

## 6. Verificación posterior al despliegue (05/12/2026, versión 0.3.0)

| Comprobación | Resultado medido |
|---|---|
| Sin sesión, `/api/products` | 401 en Render y en Vercel |
| Clave incorrecta | 401 |
| Cuenta de consulta | Pronostica (200); no crea auditorías ni descarga respaldos (403) |
| Auditor | Crea y cuenta en Vercel; al intentar cerrar recibe 403 |
| Aprobador | Cierra en Render la auditoría creada en Vercel; la verificación dice que la cadena está íntegra |
| Respaldo | Descarga correcta para el aprobador |
| Cookie | `Secure` y `HttpOnly` |
| Pronóstico y seguimiento | Iguales en local y en la nube |

## 7. Operación

- **Cuentas:** `auth.py crear | listar | clave | desactivar`. Se recomienda cambiar las contraseñas iniciales tras la sustentación y rotar la contraseña de Neon.
- **Respaldo:**
  - Desde la app (aprobador): "Seguridad y respaldo" → "Descargar respaldo".
  - Completo, por consola: `respaldo.py exportar respaldo.json --con-usuarios`. Se guarda fuera del repositorio.
  - Además, Neon permite restaurar la base a un instante pasado.
- **Restaurar:** `respaldo.py restaurar respaldo.json DESTINO`, sobre una base **vacía** (una carpeta nueva o una URL de PostgreSQL). Nunca sobrescribe. Se probó con los datos reales de Neon: el resultado fue idéntico (`docs/evidencias/prueba_restauracion_2026-12-05.json`).
- **Datos:** en la nube la importación está desactivada; en local, "Actualizar el histórico" (aprobador).
- **Monitoreo:** revisar la sección de seguimiento, el IRA de las auditorías y el registro de accesos.

## 8. Plan de reversión (*rollback*)

- Cada versión tiene su etiqueta de git (`v0.1.6`, `v0.2.0`, `v0.3.0`) y una copia en `versiones_previas/`.
- Para volver atrás se publica la etiqueta anterior en `main`: Render y Vercel se actualizan solos.
- Los datos se recuperan con el respaldo o con la restauración a un instante pasado de Neon.
- El cambio de política de la 0.1.2 se revierte con `SAFETY_MULTIPLIER = 1,0`. Se comprobó que así se recupera la sugerencia anterior.

## 9. Mantenimiento

- **Correctivo:** cada defecto se corrige con una prueba que lo reproduce y se registra en `CAMBIOS.md` e `INFORME_CAMBIOS.md`.
- **Evolutivo:**
  - reentrenar solo con datos reales y un protocolo fijado antes; la reproducción muestra cómo comprobar el resultado;
  - un SKU nuevo exige ampliar el catálogo y los plazos, y reentrenar.

## 10. Limitaciones y requisitos para un piloto

- Los datos son **sintéticos** y los almacenes, **ficticios**.
- Sin doble factor de autenticación, sin recuperación de contraseña por correo y sin límite de peticiones por dirección IP.
- Respaldos manuales, no programados.
- Para un piloto faltan:
  - ventas reales con días sin stock, plazos medidos y costos;
  - integración con la fuente real;
  - criterios de aceptación acordados con el negocio;
  - comparación con la operación actual.

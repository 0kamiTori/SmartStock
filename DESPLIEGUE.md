# Despliegue en la nube: Render, Vercel y Neon (versión 0.1.5)

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides*

La app sigue funcionando en local igual que antes (`python app.py`, SQLite en `runtime/`). Para la nube se añadió:

| Pieza | Para qué |
|---|---|
| **Neon** (PostgreSQL gestionado) | Base de datos compartida y persistente. Se activa con la variable `DATABASE_URL`; sin ella se usa SQLite. |
| **Render** (`render.yaml`) | Ejecuta el servidor de siempre (`python app.py`) en un servicio web. |
| **Vercel** (`vercel.json`) | Ejecuta la misma lógica como función sin servidor, a través del objeto WSGI `app` de `app.py`. |

**¿Por qué Neon?** En Vercel cada petición puede atenderla una instancia distinta y temporal. SQLite viviría en `/tmp`: no se comparte entre instancias y se borra. Con Neon el historial y las importaciones persisten. Render y Vercel pueden usar la **misma** base de Neon.

## Variables de entorno

| Variable | Valor | Efecto |
|---|---|---|
| `DATABASE_URL` | cadena de conexión de Neon (`postgresql://…?sslmode=require`) | Usa PostgreSQL en lugar de SQLite. |
| `SMARTSTOCK_SEED_DEMO` | `1` | Si la base está vacía, carga los datos base **y** los 55 días sintéticos de demostración. Solo ocurre una vez. |
| `SMARTSTOCK_ALLOW_IMPORT` | `0` | La URL pública no admite importar CSV (evita que cualquiera altere la demostración). Con `1` se permite. |
| `ALLOWED_HOSTS` | `midominio.com,otro.com` | Solo si usas un dominio propio. Los dominios `*.onrender.com` y `*.vercel.app` del proyecto se reconocen solos. |
| `HOST` | `0.0.0.0` | Solo Render: escuchar fuera del equipo local. `PORT` lo pone Render. |

## Paso 1 · Neon

1. Entra en https://neon.tech y crea un proyecto (región cercana, p. ej. AWS US East).
2. En **Connect**, copia la cadena de conexión **pooled** (el host contiene `-pooler`). Es un secreto: no la subas al repositorio.
3. No hace falta crear tablas: la app las crea y siembra los datos en el primer arranque.

## Paso 2 · Subir el código a GitHub

Render necesita un repositorio. El proyecto ya tiene `git` inicializado con un primer commit.

```
cd C:\DesarrolloEmpresariales\SmartStock_AI_Inventario
git remote add origin https://github.com/<tu-usuario>/smartstock-ai.git
git push -u origin main
```

Crea antes el repositorio vacío en GitHub (puede ser privado).

## Paso 3 · Render

1. https://dashboard.render.com → **New → Blueprint** → elige el repositorio.
2. Render lee `render.yaml` y pide `DATABASE_URL`: pega la cadena de Neon.
3. **Apply.** Al terminar, la URL es del tipo `https://smartstock-ai.onrender.com`.

Plan gratuito: el servicio se duerme tras 15 minutos sin uso y tarda ~1 minuto en despertar. Ábrelo un rato antes de la sustentación.

## Paso 4 · Vercel

1. https://vercel.com/new → **Import** el mismo repositorio. Framework: *Other*. No cambies los comandos.
2. En **Environment Variables** añade `DATABASE_URL` (Neon), `SMARTSTOCK_SEED_DEMO=1` y `SMARTSTOCK_ALLOW_IMPORT=0`.
3. **Deploy.** URL del tipo `https://smartstock-ai.vercel.app`.

Alternativa sin GitHub: `npx vercel login` y luego `npx vercel --prod` desde la carpeta del proyecto (pide las variables en el panel).

## Paso 5 · Verificar

En cada URL: la lista muestra 12 productos con stock al 03/12/2026; **Generar** devuelve un pronóstico; **Calcular seguimiento** muestra mean_28 con MAE 13,9; el historial guarda el escenario (y, con Neon, aparece también en la otra plataforma).

## Seguridad y límites

- Sin autenticación: cualquiera con la URL ve y genera escenarios. Los datos son sintéticos.
- Se mantienen las defensas: dominio permitido (Host), mismo origen en POST (Origin), límite de tamaño, CSP.
- Neon gratuito: 0,5 GB, suficiente (la base ocupa < 5 MB).
- Vercel: la primera petición tras un rato sin uso tarda unos segundos (arranque en frío más conexión a Neon).

## Cuentas de usuario (desde 0.3.0)

La app exige inicio de sesión. Las cuentas viven en la base (Neon), así que valen igual en Render y en Vercel. Para crearlas o cambiar contraseñas desde tu equipo:

```
set DATABASE_URL=<cadena de Neon>
.venv\Scripts\python auth.py crear USUARIO "Nombre visible" consulta|auditor|aprobador
.venv\Scripts\python auth.py clave USUARIO
.venv\Scripts\python auth.py listar
```

No definas `SMARTSTOCK_DEMO_USERS` en Render ni en Vercel: crea cuentas con contraseñas conocidas y es solo para uso local.

## Respaldo

- Desde la app (aprobador): "Seguridad y respaldo" → "Descargar respaldo" (sin usuarios).
- Completo, por consola: `python respaldo.py exportar respaldo.json --con-usuarios` (con `DATABASE_URL`). Guárdalo fuera del repositorio: contiene los hash de las contraseñas.
- Restaurar en una base vacía: `python respaldo.py restaurar respaldo.json postgresql://…` (o una carpeta nueva para SQLite). Nunca sobrescribe una base con datos.
- Neon conserva además el historial para restaurar la base a un instante pasado (panel de Neon → Restore).

# Despliegue de MindMetrics (Vercel + Supabase + Brevo)

Arquitectura de producción, todo en planes gratuitos:

| Pieza | Servicio | Para qué |
|---|---|---|
| App Django | Vercel (Hobby) | Ejecuta la app y sirve los estáticos desde su CDN. URL: `https://<proyecto>.vercel.app` |
| Base de datos | Supabase (Free) | PostgreSQL administrado. Solo la base: el login, 2FA y usuarios los maneja Django |
| Correos | Brevo (Free, 300/día) | Recuperación de contraseña. Usa el dominio `mindmetrics.cloud` solo para el correo |
| CI/CD | GitHub Actions | Chequeos, migraciones y deploy en cada merge a `main` |

Flujo de cada cambio: rama → Pull Request (corre `ci.yml`) → merge a `main` →
`deploy.yml` corre los chequeos, aplica migraciones en Supabase y despliega en Vercel.

---

## 1. Supabase (base de datos)

1. En [supabase.com](https://supabase.com) → **New project**.
   - Nombre: `mindmetrics-web`.
   - **Database password**: generar una y guardarla en el gestor de contraseñas del equipo.
   - **Región: East US (North Virginia)**, la más cercana a la región por defecto de Vercel
     (Washington D.C., `iad1`). Si están lejos, cada página se vuelve lenta.
2. Cuando el proyecto esté listo: botón **Connect** (arriba). Copiar dos cadenas:
   - **Transaction pooler** (puerto **6543**) → será `DATABASE_URL` en Vercel.
   - **Session pooler** (puerto **5432**) → será `MIGRATIONS_DATABASE_URL` en GitHub.
3. En las dos: reemplazar `[YOUR-PASSWORD]` por la clave y agregar al final `?sslmode=require`.
   Si la clave tiene caracteres especiales, codificarlos: `@`→`%40`, `#`→`%23`, `/`→`%2F`, `:`→`%3A`, `?`→`%3F`.

> No usar la "Direct connection" (`db.xxxx.supabase.co`): en el plan gratis es solo IPv6
> y GitHub Actions no la alcanza.

Las tablas no se crean a mano: el primer deploy corre `create_domain_tables` y `migrate`.

## 2. Brevo (correos de recuperación de contraseña)

Brevo exige un **dominio propio autenticado**: con un remitente `@gmail.com` reemplaza la
dirección por una genérica (`...@t-sender-sib.com`) y los correos caen en spam.
La app puede seguir en `*.vercel.app`; el dominio solo se usa para los registros DNS del correo.
Plan gratis: 300 correos al día.

1. Crear cuenta en [brevo.com](https://www.brevo.com).
2. **Senders, Domains & Dedicated IPs → Domains → Add a domain** → `mindmetrics.cloud`.
   Brevo muestra registros DNS (código de verificación de Brevo, DKIM y DMARC). Crearlos en el
   panel donde se administra el DNS del dominio y pulsar **Authenticate**. Puede tardar unas horas.
3. **Senders → Add a sender**: `Soporte MindMetrics` / `no-reply@mindmetrics.cloud`.
   No hace falta tener un buzón real en esa dirección para enviar.
4. **SMTP & API → API Keys → Generate a new API key** → nombre `mindmetrics-prod`.
   Copiarla (solo se muestra una vez) → será `BREVO_API_KEY` en Vercel.
5. **Security → Authorized IPs** → **desactivar** el bloqueo de IPs desconocidas para la API.
   Vercel no tiene IP fija; con el bloqueo activo, Brevo deja de enviar correos sin avisar a la app.

## 3. Vercel (la app)

1. Entrar a [vercel.com](https://vercel.com) con la cuenta de GitHub.
2. **Add New → Project** → importar el repo (si no aparece: *Adjust GitHub App Permissions*
   y darle acceso a ese repo). El nombre del proyecto define la URL: `<nombre>.vercel.app`.
3. Antes de pulsar Deploy, abrir **Environment Variables** y agregar (entorno **Production**):

   | Variable | Valor |
   |---|---|
   | `DJANGO_SECRET_KEY` | Generar con `python3 -c "import secrets; print(secrets.token_urlsafe(50))"` |
   | `DJANGO_ALLOWED_HOSTS` | `.vercel.app` |
   | `CSRF_TRUSTED_ORIGINS` | `https://*.vercel.app` |
   | `DATABASE_URL` | Cadena **Transaction pooler** (6543) de Supabase |
   | `BREVO_API_KEY` | API key de Brevo |
   | `DEFAULT_FROM_EMAIL` | `Soporte MindMetrics <no-reply@mindmetrics.cloud>` |

   `DEBUG` **no** se define: por defecto es `False`. Marcar los secretos como *Sensitive*.
4. Pulsar **Deploy**. Si este primer deploy sale antes de las migraciones y la app da error,
   es normal: se corrige solo en el paso 5.
5. Datos para GitHub:
   - **Project Settings → General → Project ID** → `VERCEL_PROJECT_ID`.
   - **Account Settings → General → Vercel ID** (cuenta personal) → `VERCEL_ORG_ID`.
   - **Account Settings → Tokens → Create** (nombre `github-actions`) → `VERCEL_TOKEN`.
   - Si no encuentras los IDs: en el proyecto local corre `npx vercel link` y ábrelos en
     `.vercel/project.json` (`orgId` y `projectId`). Esa carpeta ya está en `.gitignore`.

> `vercel.json` tiene `git.deploymentEnabled: false`: Vercel ya no despliega solo con cada
> push. Los deploys los hace GitHub Actions, después de las migraciones.

## 4. GitHub (secrets, variables y protección de `main`)

1. Repo → **Settings → Secrets and variables → Actions → Secrets → New repository secret**:
   `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`, `MIGRATIONS_DATABASE_URL` (Session pooler).
2. Pestaña **Variables → New repository variable**:
   `HEALTHCHECK_URL` = `https://<proyecto>.vercel.app/healthz/` (lo usa el keep-alive).
3. **Settings → Actions → General**: Actions habilitadas.
4. **Settings → Rules → Rulesets → New branch ruleset** para `main`:
   exigir Pull Request y que pase el check **Chequeos de Django**.

## 5. Primer despliegue

1. Merge del Pull Request a `main` (o **Actions → Deploy a producción → Run workflow**).
2. En **Actions** se ve: `ci` (chequeos + pruebas) → `deploy` (migraciones + Vercel).
3. Probar `https://<proyecto>.vercel.app/healthz/` → debe responder `{"status": "ok"}`.
4. Probar a mano: registro, login con 2FA, recuperación de contraseña (que llegue el correo).

Si algo falla: **Vercel → Project → Logs** (en Hobby solo guarda la última hora)
y el log del job en GitHub Actions.

## 6. Cierre

- Apagar/terminar el EC2 para evitar cobros.
- Crear el superusuario de Django (opcional), desde un PC con el proyecto y un entorno de Python:
  ```bash
  DATABASE_URL="<Session pooler>" DJANGO_SECRET_KEY=temporal python manage.py createsuperuser
  ```

## Opcional: dominio propio

Si más adelante quieren usar un dominio: Vercel → Project → **Settings → Domains** → agregarlo
y crear en el DNS los registros que muestre Vercel (el HTTPS es automático). Luego agregar el
dominio a `DJANGO_ALLOWED_HOSTS` y `https://<dominio>` a `CSRF_TRUSTED_ORIGINS` (separados por
comas) y actualizar `HEALTHCHECK_URL`.

---

## Desarrollo local (Docker, igual que antes)

```bash
cp .env.example .env        # DEBUG=True y correos impresos en la terminal
docker compose up --build
```

## Mantenimiento

- **Keep-alive**: `keepalive.yml` llama a `/healthz/` cada 3 días para que Supabase no pause
  el proyecto. GitHub apaga los workflows programados tras 60 días sin actividad en el repo:
  si pasa, reactivarlo en la pestaña Actions.
- **Pruebas**: el job de pytest es obligatorio: si un test falla, el CI queda en rojo y
  `deploy.yml` no despliega. Para correrlas en local: `cd backend && pytest` (Python 3.12).
- **Migraciones**: solo cambios aditivos en cada deploy (agregar columnas/tablas). Para borrar
  una columna: primero un deploy que deje de usarla, luego otro que la elimine.
- **Dependencias**: están en `requirements.txt` (Docker) y en `pyproject.toml` (Vercel).
  Si se cambia una, cambiar la otra.
- **Dataset (CSV)**: `postgres/*.csv` están en `.gitignore`. Guardarlos fuera del repo;
  la app no los necesita para funcionar.

<div align="center">
  <img src="frontend/static/img/logo-mindmetrics.png" alt="Logo MindMetrics" width="150">
  <h1>Psicoingenieros | MindMetrics</h1>
  <p><strong>Plataforma web predictiva y preventiva para la gestión de la salud mental.</strong></p>

  [![Python](https://img.shields.io/badge/Backend-Python%203.12-blue?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
  [![Django](https://img.shields.io/badge/Framework-Django-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
  [![Vercel](https://img.shields.io/badge/Deploy-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://vercel.com/)
  [![Supabase](https://img.shields.io/badge/Database-Supabase-3FCF8E?style=for-the-badge&logo=supabase&logoColor=white)](https://supabase.com/)
  [![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
  [![Docker](https://img.shields.io/badge/Local-Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
</div>

---

## 🚀 Sobre el Proyecto

**MindMetrics** es una plataforma de salud mental predictiva y preventiva orientada al monitoreo y análisis automatizado de variables comportamentales en la población adulta de la ciudad de Santiago de Cali. El sistema combina el desarrollo web robusto con un módulo analítico experto para mitigar brechas de acceso en el bienestar emocional.

- **Aplicación en producción:** https://mind-metrics-web.vercel.app
- **Manual de usuario:** <!-- TODO: reemplazar por el enlace al manual de usuario --> _pendiente de publicar_

### ✨ Características Principales
* **Seguridad Multi-Factor:** Autenticación de doble factor (2FA) integrada nativamente mediante algoritmos TOTP y códigos de respaldo.
* **Despliegue Serverless:** La aplicación corre en Vercel y la base de datos en Supabase, con migraciones y despliegue automáticos en cada merge a `main`.
* **Entorno Local Contenerizado:** Desarrollo con Docker y Docker Compose, sin depender de servicios externos.
* **Gestión Estática Eficiente:** Estáticos servidos desde el CDN de Vercel, con WhiteNoise como respaldo.
* **Persistencia Segura y Coherente:** Replicación e integridad transaccional unificada entre el CustomUser y los modelos de dominio.

---

## 📚 Documentación

| Documento | Enlace |
| :--- | :--- |
| **Manual de usuario** | <!-- TODO: reemplazar por el enlace al manual de usuario --> _pendiente de publicar_ |
| **Guía de despliegue** | [DEPLOY.md](DEPLOY.md) |
| **Variables de entorno** | [.env.example](.env.example) |

---

## 📘 Manual de usuario

- **Versión navegable en GitHub:** [docs/manual-usuario/](docs/manual-usuario/)
- **PDF:** [Descargar el manual en PDF](https://github.com/Nas-vs/mindMetrics-Web/raw/main/docs/manual-usuario/assets/Manual_de_Usuario_MindMetrics.pdf)
- **Versión web (GitBook):** próximamente

---

## 🛠️ Stack Tecnológico

| Componente | Tecnología | Propósito |
| :--- | :--- | :--- |
| **Backend / Core** | Python 3.12 & Django 4.2 | Lógica de negocio, controladores MVT y seguridad |
| **Módulo Analítico** | Algoritmos de IA | Para la estimación de riesgo emocional |
| **Base de Datos** | PostgreSQL 15 (Supabase) | Almacenamiento relacional persistente en tercera forma normal |
| **Hosting** | Vercel | Ejecución serverless de la aplicación y CDN de estáticos |
| **Correo** | Brevo (django-anymail) | Envío de correos de recuperación de contraseña |
| **Servidor Estáticos** | WhiteNoise | Respaldo para servir assets fuera del CDN de Vercel |
| **CI/CD** | GitHub Actions | Chequeos, migraciones y despliegue automático |
| **Entorno Local** | Docker & Docker Compose | Contenerización y aislamiento de entornos lógicos |

---

## ☁️ Arquitectura de Producción (Vercel + Supabase)

| Pieza | Servicio | Función |
| :--- | :--- | :--- |
| **Aplicación Django** | Vercel | Ejecuta la app como función serverless y sirve los estáticos desde su CDN |
| **Base de datos** | Supabase | PostgreSQL administrado; el login, 2FA y usuarios los sigue manejando Django |
| **Correos** | Brevo | Recuperación de contraseña |
| **CI/CD** | GitHub Actions | Automatiza chequeos, migraciones y despliegue |

### Archivos de la adaptación a Vercel

* **`vercel_wsgi.py`:** Punto de entrada WSGI. Agrega `backend/` al path y expone `application`; `WSGI_APPLICATION` en `settings.py` apunta a él.
* **`pyproject.toml`:** Dependencias de ejecución que instala Vercel. Deben mantenerse sincronizadas con `requirements.txt`, que usa Docker.
* **`vercel.json`:** Configuración de la función. Los despliegues automáticos de Vercel por Git están desactivados: los hace GitHub Actions después de las migraciones.
* **`.python-version`:** Fija Python 3.12.
* **`backend/mi_plataforma/settings.py`:** Configuración por variables de entorno y segura por defecto (`DEBUG=False`, exige `DJANGO_SECRET_KEY`). Admite `DATABASE_URL` y se ajusta al pooler de Supabase.

### Flujo de despliegue

1. Los cambios se trabajan en una rama y se abre un Pull Request hacia `main`.
2. El workflow **CI** (`ci.yml`) ejecuta los chequeos de Django y las pruebas.
3. Al hacer merge a `main`, el workflow **Deploy a producción** (`deploy.yml`) corre los chequeos, aplica las migraciones en Supabase y despliega en Vercel.
4. El workflow **Keep-alive** (`keepalive.yml`) llama a `/healthz/` cada 3 días para que Supabase no pause el proyecto por inactividad.

El endpoint `/healthz/` confirma que la app responde y que la base de datos contesta: devuelve `{"status": "ok"}`.

La configuración paso a paso de Supabase, Brevo, Vercel y los secrets de GitHub está en [DEPLOY.md](DEPLOY.md).

---

## 🔧 Configuración y Desarrollo Local

### Requisitos Previos
Disponer de **Docker** y **Docker Compose** instalados en la máquina local.

### Pasos para iniciar el entorno:

1. **Clonar el repositorio:**
   ```bash
   git clone https://github.com/Nas-vs/mindMetrics-Web.git
   cd mindMetrics-Web
   ```

2. **Crear el archivo de variables de entorno:**
   ```bash
   cp .env.example .env
   ```
   Con los valores por defecto, `DEBUG=True` y los correos se imprimen en la terminal. El archivo `.env` nunca se sube al repositorio.

3. **Levantar los contenedores:**
   ```bash
   docker compose up --build -d
   ```

4. **Abrir la aplicación** en http://localhost:8000.

### Contenedores del entorno local

* **`web_ia`:** Capa de aplicación. Aloja el núcleo de Django, los layouts MVT, las validaciones criptográficas de Argon2 y el motor experto de Inteligencia Artificial.
* **`db`:** Motor transaccional PostgreSQL con volúmenes de datos persistentes.

### Ejecución sin Docker

Con Python 3.12 y una base PostgreSQL disponible:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export DEBUG=True DATABASE_URL=postgresql://USUARIO:CLAVE@localhost:5432/BASE
python manage.py create_domain_tables
python manage.py migrate
python manage.py runserver
```

### Pruebas

```bash
cd backend && pytest
```

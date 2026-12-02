# product_service — Django REST + PostgreSQL con Docker Compose

Microservicio de productos (catálogo) construido con **Django 5.2** y **Django REST Framework**, contenerizado
con un **Dockerfile multi-stage** (usuario no-root) y orquestado con **Docker Compose v2** junto a **PostgreSQL 15**.
Incluye endpoint de **health check**, interfaz web de administración del catálogo y despliegue local escalable.

> Práctica Semana 14 · Desarrollo de Aplicaciones Web (IS093A) · UNCP – FIS
> Autor: **Chahuayo Martinez, Juan Carlos**

---

## 1. Requisitos

| Herramienta | Versión usada |
|---|---|
| Docker Desktop / Engine | 29.10.1 |
| Docker Compose | v5.8.1 (Compose Specification v2) |
| Python (solo para desarrollo local) | 3.11+ (imagen: `python:3.11-slim`) |
| Git | 2.53 |

## 2. Instalación y despliegue

```bash
# 1. Clonar
git clone https://github.com/devjuancarlos10/semana14-daw-practica-01.git && cd semana14-daw-practica-01

# 2. Variables de entorno (NUNCA commitear .env)
cp .env.example .env
#    editar DJANGO_SECRET_KEY y POSTGRES_PASSWORD con valores propios, p. ej.:
python -c "import secrets; print(secrets.token_urlsafe(50))"

# 3. Construir y levantar
docker compose up --build -d

# 4. Verificar
docker compose ps                     # web y db en estado (healthy)
curl http://localhost:8000/health/    # {"status": "ok", "database": {"status": "up", ...}}
```

Abrir **http://localhost:8000/** (interfaz web) o **http://localhost:8000/api/products/** (API navegable).

### Comandos útiles

| Acción | Comando |
|---|---|
| Ver logs del servicio web | `docker compose logs -f web` |
| Escalar a 2 réplicas | `docker compose up -d --scale web=2` (puertos 8000 y 8001) |
| Uso de recursos | `docker stats --no-stream` |
| Ejecutar pruebas | `docker compose exec web python manage.py test api` |
| Crear superusuario | `docker compose exec web python manage.py createsuperuser` |
| Detener (conserva datos) | `docker compose down` |
| Detener y borrar volumen | `docker compose down -v` |

### Desarrollo local sin Docker (Paso 1)

```bash
python -m venv venv && venv\Scripts\activate      # Windows
pip install -r requirements.txt
set DJANGO_DEBUG=True
python manage.py migrate && python manage.py seed_products
python manage.py runserver
```

Sin `POSTGRES_HOST` el proyecto usa SQLite **solo para desarrollo**; en el contenedor siempre usa PostgreSQL.

## 3. Arquitectura

```mermaid
flowchart LR
    U[Navegador / Postman] -- "HTTP :8000-8001" --> W
    subgraph host[Host Windows - Docker Desktop]
      subgraph fe[red frontend - bridge]
        W["web (x N réplicas)<br/>gunicorn + Django/DRF<br/>usuario app (uid 10001)"]
      end
      subgraph be[red backend - bridge internal]
        W -- "TCP 5432<br/>host = db" --> D[("db<br/>PostgreSQL 15-alpine")]
      end
      D --- V[(volumen pgdata)]
    end
```

```
                 ┌──────────────────────── Docker host ─────────────────────────┐
 Navegador ──────┼─► :8000/:8001 ┌──────────────────┐        ┌────────────────┐ │
 Postman         │               │ web (gunicorn)   │  5432  │ db             │ │
                 │               │ Django + DRF     ├───────►│ PostgreSQL 15  │ │
                 │               │ user: app        │        │ sin puertos al │ │
                 │               └──────────────────┘        │ host           │ │
                 │   red: frontend        red: backend (internal: true)        │ │
                 │                                           └───────┬────────┘ │
                 │                                       volumen: pgdata        │
                 └──────────────────────────────────────────────────────────────┘
```

* **web** está en ambas redes: `frontend` (publicada al host) y `backend` (para hablar con la BD).
* **db** solo está en `backend`, marcada `internal: true`: no tiene salida a Internet ni puertos publicados.
* Django resuelve la BD usando el **nombre del servicio** (`POSTGRES_HOST=db`) gracias al DNS interno de Docker.

## 4. Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/` | Interfaz web (catálogo, formulario CRUD, estado de salud) |
| GET | `/health/` | Health check: `200` si la BD responde, `503` si no |
| GET | `/api/products/` | Listar (paginado; filtros `?categoria=`, `?search=`, `?page_size=`) |
| POST | `/api/products/` | Crear producto |
| GET | `/api/products/{id}/` | Detalle |
| PUT / PATCH | `/api/products/{id}/` | Actualizar total / parcial |
| DELETE | `/api/products/{id}/` | Eliminar |
| GET | `/admin/` | Admin de Django |

Modelo `Product`: `nombre`, `precio` (decimal ≥ 0), `stock` (entero ≥ 0), `categoria`
(`electronica`, `hogar`, `ropa`, `alimentos`, `otros`), `creado`, `actualizado`.

Pruebas: colección Postman en [`docs/product_service.postman_collection.json`](docs/product_service.postman_collection.json)
y peticiones para la extensión REST Client en [`api.http`](api.http).

## 5. Decisiones técnicas

| Decisión | Motivo |
|---|---|
| **Multi-stage build** (builder → runtime) | Las dependencias se instalan en un virtualenv en la etapa *builder* y solo se copia `/opt/venv` a la imagen final. Imagen final: **324 MB** frente a **1.73 GB** de una imagen de una sola etapa basada en `python:3.11` (−81 %). |
| `python:3.11-slim` | Base Debian mínima; compatible con wheels binarios (`psycopg[binary]`) sin compilar. |
| **Usuario no-root** `app` (uid/gid 10001, sin shell ni home) | Si se compromete el proceso, no tiene privilegios de root en el contenedor. |
| `COPY requirements.txt` antes que el código | Aprovecha la caché de capas: cambiar código no reinstala dependencias (verificado: todas las capas `CACHED` al reconstruir). |
| `pip --no-cache-dir`, `.dockerignore` | No se guardan cachés de pip; no entran `venv/`, `__pycache__/`, `.git/`, `.env`, `db.sqlite3` al contexto. |
| **gunicorn** (3 workers) en lugar de `runserver` | Servidor WSGI de producción; `runserver` no es seguro ni eficiente. |
| `entrypoint.sh` con `exec "$@"` | gunicorn queda como PID 1 y recibe SIGTERM → **graceful shutdown** (verificado en logs). |
| `HEALTHCHECK` con `urllib` | La imagen slim no trae curl; evitar instalarlo reduce tamaño y superficie de ataque. |
| `/health/` ejecuta `SELECT 1` | Es un *readiness check* real: devuelve 200 solo si PostgreSQL responde, 503 en caso contrario. |
| `depends_on: condition: service_healthy` | web arranca solo cuando `pg_isready` confirma que la BD acepta conexiones. |
| Credenciales en `.env` + `${VAR:?}` en el YAML | Nada sensible en el repositorio; Compose falla con mensaje claro si falta una variable. |
| BD sin `ports:` + red `internal` | PostgreSQL no es accesible desde el host ni desde Internet. |
| Volumen nombrado `pgdata` | Los datos sobreviven a `docker compose down` y a la recreación de contenedores. |
| Rango de puertos `8000-8001:8000` | Permite `--scale web=2` sin conflicto "port is already allocated". |
| Límites `deploy.resources.limits` | Evita que un contenedor consuma toda la memoria del host; visibles en `docker stats`. |
| WhiteNoise + `collectstatic` en build | gunicorn sirve los estáticos comprimidos sin un servidor extra. |
| Logs a stdout con formato `clave=valor` | Los recoge `docker compose logs`; fáciles de filtrar. |

## 6. Problemas encontrados y soluciones

| Problema | Causa | Solución |
|---|---|---|
| `docker: command not found` | Docker Desktop no estaba instalado (restos de una desinstalación). | `winget install Docker.DockerDesktop`. |
| `Control server error: Permission denied: '/home/app'` en logs | gunicorn 27 crea un socket de control en `$HOME`; el usuario no-root no tiene home. | `--no-control-socket` (no se usa esa función); se mantiene el usuario sin home. |
| `JSON parse error - 'utf-8' codec can't decode byte 0xe1` al hacer POST con curl | La consola de Windows envió "á" en Latin-1. | Enviar el cuerpo desde un archivo UTF-8 (`--data-binary @nuevo.json`) o usar Postman. |
| El puerto 5432 del host responde aunque la BD no lo publica | Hay un PostgreSQL nativo de Windows escuchando en 5432. | Se confirmó con `docker port` / `PortBindings = {}` que el contenedor no publica puertos; por eso es buena práctica no exponer la BD (evita choques). |
| `port is already allocated` al escalar | Dos réplicas no pueden publicar el mismo puerto del host. | Rango `8000-8001:8000`. Nota: la asignación de puerto a cada réplica no es fija; en producción se usaría un balanceador (nginx/Traefik). |

## 7. Estructura

```
product_service/
├── .env                  # Variables reales (NO se commitea)
├── .env.example          # Plantilla de variables
├── .dockerignore
├── .gitignore / .gitattributes
├── docker-compose.yml    # web + db, redes, volumen
├── Dockerfile            # multi-stage, no-root, HEALTHCHECK, gunicorn
├── entrypoint.sh         # migraciones + exec gunicorn
├── requirements.txt
├── manage.py
├── api.http              # pruebas REST Client
├── product_service/      # settings.py (BD por variables de entorno), urls.py, wsgi.py
├── api/
│   ├── models.py         # Product
│   ├── serializers.py    # ProductSerializer
│   ├── views.py          # ProductViewSet + interfaz web
│   ├── urls.py           # router DRF
│   ├── health.py         # /health/
│   ├── templates/ static/  # interfaz web
│   └── management/commands/seed_products.py
└── docs/                 # capturas de evidencia y colección Postman
```

## 8. Evidencias

| | |
|---|---|
| Interfaz en Docker | ![](docs/capturas/11_docker_interfaz_crear.png) |
| `docker compose ps` | ![](docs/capturas/31_compose_ps.png) |
| `/health/` | ![](docs/capturas/33_health_json.png) |
| Health 503/200 | ![](docs/capturas/34_health_503.png) |
| `docker stats` | ![](docs/capturas/40_stats.png) |
| Escalado | ![](docs/capturas/39_scale.png) |
| Logs | ![](docs/capturas/35_logs_web.png) |

## 9. Uso de IA

Se usó un asistente de IA (Claude) como apoyo. Los puntos donde la IA ayudó a resolver errores de
contenedorización están marcados en el código con el formato
`# IA: [problema] → Solución manual: [explicación técnica]` (ver `Dockerfile` y `docker-compose.yml`).

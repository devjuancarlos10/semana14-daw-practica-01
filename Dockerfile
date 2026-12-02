# syntax=docker/dockerfile:1
# =============================================================================
#  product_service - Dockerfile multi-stage
#  Etapa 1 (builder): compila/instala dependencias en un virtualenv aislado.
#  Etapa 2 (runtime): imagen final mínima, sin herramientas de compilación,
#                     ejecutada por un usuario NO-root.
# =============================================================================

# ---------- Etapa 1: builder -------------------------------------------------
FROM python:3.11-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /build

# Se crea un virtualenv para copiarlo completo a la etapa final
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copiar SOLO requirements.txt primero: si el código cambia pero las
# dependencias no, Docker reutiliza esta capa desde la caché.
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt


# ---------- Etapa 2: runtime -------------------------------------------------
FROM python:3.11-slim AS runtime

LABEL org.opencontainers.image.title="product_service" \
      org.opencontainers.image.description="Microservicio de productos (Django + DRF)" \
      org.opencontainers.image.authors="Chahuayo Martinez, Juan Carlos"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PORT=8000

# Usuario y grupo sin privilegios (UID/GID fijos, sin shell de login)
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app

# Solo se copia el virtualenv ya construido (no gcc, no caché de pip)
COPY --from=builder /opt/venv /opt/venv

# Código de la aplicación, con dueño = usuario no-root
COPY --chown=app:app . .

# Recolectar estáticos en build time (no requiere BD ni secretos reales)
RUN DJANGO_SECRET_KEY=build-only-key python manage.py collectstatic --noinput \
 && chmod +x /app/entrypoint.sh \
 && chown -R app:app /app/staticfiles

# A partir de aquí todo se ejecuta como usuario no-root
USER app

EXPOSE 8000

# HEALTHCHECK: consulta /health/ (que a su vez verifica la BD). Se usa Python
# porque la imagen slim no incluye curl/wget.
# IA: [python:3.11-slim no trae curl/wget para el HEALTHCHECK] → Solución manual: usar urllib de la stdlib de Python en lugar de instalar curl (menos paquetes = menor superficie de ataque y menor tamaño)
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=3 \
  CMD python -c "import sys,urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health/', timeout=4).status == 200 else 1)" || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]

# Servidor WSGI de producción (nunca runserver dentro del contenedor).
# --graceful-timeout permite terminar peticiones en curso al recibir SIGTERM.
# IA: [log "Control server error: Permission denied: '/home/app'" en gunicorn 27] → Solución manual: el usuario no-root no tiene HOME (--no-create-home) y gunicorn 27 crea ahí su socket de control; como no se usa, se desactiva con --no-control-socket en vez de dar más permisos
CMD ["gunicorn", "product_service.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--no-control-socket", \
     "--workers", "3", \
     "--timeout", "30", \
     "--graceful-timeout", "20", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "--log-level", "info"]

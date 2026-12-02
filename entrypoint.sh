#!/bin/sh
# Punto de entrada del contenedor web.
# 1) Aplica migraciones pendientes (idempotente: con --scale web=2 ambas réplicas
#    pueden ejecutarlo; Django usa transacciones y la segunda no encuentra cambios).
# 2) Con `exec` gunicorn reemplaza al shell y pasa a ser PID 1, de modo que recibe
#    directamente SIGTERM de `docker stop` -> apagado ordenado (graceful shutdown).
set -e

echo "entrypoint: aplicando migraciones..."
python manage.py migrate --noinput

if [ "${SEED_DEMO_DATA:-false}" = "true" ]; then
  python manage.py seed_products
fi

echo "entrypoint: iniciando: $*"
exec "$@"

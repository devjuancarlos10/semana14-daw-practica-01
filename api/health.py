"""Endpoint /health/ (readiness): retorna 200 SOLO si la base de datos responde."""
import logging
import socket
import time

from django.db import connection
from django.db.utils import DatabaseError
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

logger = logging.getLogger("api.health")


@never_cache
@require_GET
def health(request):
    start = time.perf_counter()
    payload = {
        "service": "product_service",
        "instance": socket.gethostname(),
        "timestamp": timezone.now().isoformat(),
    }
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        payload.update(
            status="ok",
            database={"status": "up", "engine": connection.vendor, "latency_ms": latency_ms},
        )
        return JsonResponse(payload, status=200)
    except DatabaseError as exc:
        logger.error("health check failed: database unavailable (%s)", exc.__class__.__name__)
        payload.update(status="error", database={"status": "down", "error": exc.__class__.__name__})
        return JsonResponse(payload, status=503)

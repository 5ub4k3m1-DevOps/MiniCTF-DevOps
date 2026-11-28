"""Observabilidad del microservicio (IE1).

Reune las tres piezas que la rubrica exige poder *ver* del servicio:

* **Metricas** (uso, latencia y errores) expuestas en ``/metrics`` en formato
  Prometheus, para que un Prometheus externo las scrapee.
* **Logs** estructurados en JSON a ``stdout``, legibles por ``docker logs`` o
  ``kubectl logs`` y faciles de parsear.
* **Disponibilidad**, que se deduce del endpoint ``/health`` ya existente y de
  la serie ``up`` que genera Prometheus al scrapear.

Todo vive en un solo modulo para que ``main.py`` solo tenga que llamar a
``setup_observability(app)``.
"""

import json
import logging
import time
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from prometheus_fastapi_instrumentator import Instrumentator, metrics

logger = logging.getLogger("mini_ctf")

# Campos opcionales que el middleware adjunta a cada registro de acceso.
_ACCESS_FIELDS = ("method", "path", "status", "duration_ms", "client")


class JsonLogFormatter(logging.Formatter):
    """Formatea cada log como una linea JSON (un objeto por evento)."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for field in _ACCESS_FIELDS:
            if hasattr(record, field):
                payload[field] = getattr(record, field)
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def setup_logging(level: int = logging.INFO) -> None:
    """Envia logs JSON a stdout. Idempotente (no duplica handlers)."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())

    logger.setLevel(level)
    logger.handlers.clear()
    logger.addHandler(handler)
    logger.propagate = False


def _add_access_logging(app: FastAPI) -> None:
    """Registra en JSON metodo, ruta, estado y duracion de cada peticion."""

    @app.middleware("http")
    async def access_log(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "http_request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": duration_ms,
                "client": request.client.host if request.client else None,
            },
        )
        return response


def _instrument_metrics(app: FastAPI) -> None:
    """Expone metricas Prometheus en ``/metrics``.

    * ``http_requests_total`` con etiquetas ``handler``/``method``/``status``
      cubre el **uso** y los **errores** (status 5xx).
    * ``http_request_duration_seconds`` cubre la **latencia**.

    ``should_group_status_codes=False`` mantiene el codigo exacto (p. ej. 500),
    para poder filtrar los 5xx en el dashboard.
    """
    instrumentator = Instrumentator(
        should_group_status_codes=False,
        should_ignore_untemplated=True,
        excluded_handlers=["/metrics"],
    )
    instrumentator.add(metrics.requests())
    instrumentator.add(metrics.latency())
    instrumentator.instrument(app).expose(
        app, endpoint="/metrics", include_in_schema=True, tags=["infra"]
    )


def setup_observability(app: FastAPI) -> None:
    """Punto de entrada unico: logs + metricas para la app."""
    setup_logging()
    _add_access_logging(app)
    _instrument_metrics(app)
    logger.info("observabilidad inicializada")

import logging
from time import perf_counter
from urllib.parse import quote
from uuid import uuid4

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from src.shared.request_context import reset_request_id, set_request_id

logger = logging.getLogger("portal.http")


class LoggingMiddleware(BaseHTTPMiddleware):
    """Uma linha por requisição, com o mesmo request_id que os serviços usam nos logs deles."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = uuid4().hex[:12]
        token = set_request_id(request_id)
        started_at = perf_counter()
        # A rota vem decodificada: quote impede que uma quebra de linha forje registros no log.
        rota = quote(request.scope["path"])
        ip = request.client.host if request.client else "-"
        try:
            response = await call_next(request)
        except Exception:
            logger.exception(
                "request_id=%s fase=erro rota=%s metodo=%s duracao_ms=%.2f",
                request_id,
                rota,
                request.method,
                (perf_counter() - started_at) * 1000,
            )
            raise
        finally:
            reset_request_id(token)

        logger.info(
            "request_id=%s fase=fim titulo=%s rota=%s metodo=%s ip=%s status=%s duracao_ms=%.2f",
            request_id,
            getattr(request.scope.get("route"), "summary", None) or "-",
            rota,
            request.method,
            ip,
            response.status_code,
            (perf_counter() - started_at) * 1000,
        )
        response.headers["X-Request-ID"] = request_id
        return response

import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from src.shared.exception import PortalException

logger = logging.getLogger("portal.exceptions")

GENERIC_SUPPORT_MESSAGE = (
    "Ocorreu um erro interno ao processar a solicitação. Entre em contato com o time de infraestrutura."
)
MENSAGENS_HTTP = {
    404: "Endereço não encontrado.",
    405: "Método não permitido.",
    413: "O envio excede o tamanho permitido.",
}


def _erro(status_code: int, mensagem: str, headers: dict[str, str] | None = None, **extras: object) -> JSONResponse:
    return JSONResponse({"status": "erro", "mensagem": mensagem, **extras}, status_code, headers=headers)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(PortalException)
    async def handle_portal_exception(request: Request, exc: PortalException) -> JSONResponse:
        if exc.status_code < 500:
            return _erro(exc.status_code, exc.message, exc.headers)
        # O detalhe técnico fica só no log.
        logger.error("Erro de aplicação. metodo=%s detalhe=%s", request.method, exc.message, exc_info=exc)
        return _erro(exc.status_code, GENERIC_SUPPORT_MESSAGE)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # `input` e `ctx` ficam de fora: devolveriam a senha digitada na resposta.
        detalhes = [{campo: erro[campo] for campo in ("type", "loc", "msg")} for erro in exc.errors()]
        return _erro(422, "Dados inválidos. Revise os campos enviados.", detail=jsonable_encoder(detalhes))

    @app.exception_handler(HTTPException)
    async def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        mensagem = MENSAGENS_HTTP.get(exc.status_code, str(exc.detail))
        return _erro(exc.status_code, mensagem, dict(exc.headers) if exc.headers else None)

    @app.exception_handler(Exception)
    async def handle_generic_exception(request: Request, exc: Exception) -> JSONResponse:
        logger.error("Erro não tratado. metodo=%s", request.method, exc_info=exc)
        return _erro(500, GENERIC_SUPPORT_MESSAGE)

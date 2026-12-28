from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

CABECALHOS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}


class CabecalhosSegurancaMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def enviar(mensagem: Message) -> None:
            if mensagem["type"] == "http.response.start":
                cabecalhos = MutableHeaders(scope=mensagem)
                cabecalhos.update(CABECALHOS)
                if scope["path"].startswith("/api/"):
                    cabecalhos["Cache-Control"] = "no-store"
            await send(mensagem)

        await self.app(scope, receive, enviar)


class LimiteDeclaradoMiddleware:
    """Recusa pelo Content-Length, antes de ler o corpo, com o mesmo JSON dos outros erros.

    O limite do FastAPI continua valendo para quem não declara o tamanho ou mente sobre ele.
    """

    def __init__(self, app: ASGIApp, limite_bytes: int) -> None:
        self.app = app
        self.limite_bytes = limite_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            declarado = Headers(scope=scope).get("content-length", "0")
            if declarado.isdigit() and int(declarado) > self.limite_bytes:
                erro = {"status": "erro", "mensagem": "O envio excede o tamanho permitido."}
                await JSONResponse(erro, status_code=413)(scope, receive, send)
                return
        await self.app(scope, receive, send)

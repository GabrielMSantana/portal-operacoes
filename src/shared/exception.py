class PortalException(Exception):
    """Erro de negócio com mensagem segura para mostrar ao usuário."""

    def __init__(self, message: str, status_code: int = 400, headers: dict[str, str] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.headers = headers


class ConfiguracaoException(PortalException):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=500)


class IntegracaoException(PortalException):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=502)


class NaoEncontradoException(PortalException):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=404)


class MuitasTentativasException(PortalException):
    def __init__(self, espera_segundos: int) -> None:
        super().__init__(
            "Muitas tentativas. Aguarde alguns minutos e tente novamente.",
            status_code=429,
            headers={"Retry-After": str(max(1, espera_segundos))},
        )

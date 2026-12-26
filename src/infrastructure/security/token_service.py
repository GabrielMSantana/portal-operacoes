import hashlib
import hmac
from datetime import datetime, timedelta
from typing import Any

import jwt

from src.shared.exception import ConfiguracaoException, PortalException
from src.shared.tempo import Relogio


class TokenService:
    """JWT assinado com HS256. O token só identifica a sessão: não leva CPF, e-mail nem grupos."""

    ALGORITMO = "HS256"

    def __init__(self, segredo: str, horas_expiracao: int, relogio: Relogio = datetime.now) -> None:
        if not segredo:
            raise ConfiguracaoException("Segredo do JWT não configurado.")
        self._segredo = segredo
        self._validade = timedelta(hours=horas_expiracao)
        self._relogio = relogio

    def criar(self, dados: dict[str, str]) -> str:
        agora = self._relogio()
        conteudo = {**dados, "iat": int(agora.timestamp()), "exp": int((agora + self._validade).timestamp())}
        return jwt.encode(conteudo, self._segredo, algorithm=self.ALGORITMO)

    def ler(self, token: str) -> dict[str, Any]:
        try:
            # A validade é conferida abaixo com o relógio injetado, o mesmo das sessões.
            dados = jwt.decode(
                token,
                self._segredo,
                algorithms=[self.ALGORITMO],
                options={"require": ["exp", "nm_login", "session_key"], "verify_exp": False, "verify_iat": False},
            )
            expira_em = int(dados["exp"])
        except (jwt.InvalidTokenError, TypeError, ValueError) as exc:
            raise PortalException("Token de autenticação inválido.", status_code=401) from exc
        if self._relogio().timestamp() >= expira_em:
            raise PortalException("Sessão expirada. Faça login novamente.", status_code=401)
        return dados

    def assinar(self, texto: str) -> str:
        """HMAC para guardar tokens curtos: sem o segredo, um hash de 6 dígitos seria quebrado na hora."""
        return hmac.new(self._segredo.encode("utf-8"), texto.encode("utf-8"), hashlib.sha256).hexdigest()

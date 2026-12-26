from datetime import datetime, timedelta
from threading import Lock

from src.shared.exception import MuitasTentativasException
from src.shared.tempo import Relogio


class LimitadorMemoria:
    """Bloqueia uma chave depois de N tentativas dentro da janela.

    Fica na memória do processo: com várias instâncias da API, cada uma conta as suas.
    """

    LIMPAR_ACIMA_DE = 10_000

    def __init__(self, maximo: int, janela: timedelta, relogio: Relogio = datetime.now) -> None:
        self._maximo = maximo
        self._janela = janela
        self._relogio = relogio
        self._tentativas: dict[str, list[datetime]] = {}
        self._trava = Lock()

    def verificar(self, chave: str) -> None:
        with self._trava:
            recentes = self._recentes(chave)
            if len(recentes) >= self._maximo:
                liberado_em = recentes[-self._maximo] + self._janela
                raise MuitasTentativasException(int((liberado_em - self._relogio()).total_seconds()))

    def registrar(self, chave: str) -> None:
        with self._trava:
            if len(self._tentativas) > self.LIMPAR_ACIMA_DE:
                for antiga in list(self._tentativas):
                    self._recentes(antiga)
            self._tentativas[chave] = [*self._recentes(chave), self._relogio()]

    def limpar(self, chave: str) -> None:
        with self._trava:
            self._tentativas.pop(chave, None)

    def _recentes(self, chave: str) -> list[datetime]:
        corte = self._relogio() - self._janela
        recentes = [momento for momento in self._tentativas.get(chave, []) if momento > corte]
        if recentes:
            self._tentativas[chave] = recentes
        else:
            self._tentativas.pop(chave, None)
        return recentes

import logging
from calendar import monthrange
from collections import OrderedDict
from collections.abc import Callable, Hashable
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from dataclasses import replace
from datetime import date, timedelta
from threading import Lock
from time import monotonic, perf_counter
from typing import Any

from src.application.ports.emails import FiltroEnvios, PainelEmailsRepository
from src.shared.exception import PortalException
from src.shared.request_context import get_request_id
from src.shared.tempo import Relogio, para_datetime, texto_data

logger = logging.getLogger("portal.emails")

Payload = dict[str, Any]


class CacheTemporario:
    """Cache em memória com validade e tamanho máximo."""

    def __init__(self, validade_segundos: float, maximo: int, relogio: Callable[[], float] = monotonic) -> None:
        self._validade = validade_segundos
        self._maximo = maximo
        self._relogio = relogio
        self._itens: OrderedDict[Hashable, tuple[float, Payload]] = OrderedDict()
        self._trava = Lock()

    def buscar(self, chave: Hashable) -> Payload | None:
        with self._trava:
            expira_em, valor = self._itens.get(chave, (0.0, None))
            if valor is not None and self._relogio() < expira_em:
                return valor
            self._itens.pop(chave, None)
            return None

    def guardar(self, chave: Hashable, valor: Payload) -> None:
        with self._trava:
            self._itens.pop(chave, None)
            self._itens[chave] = (self._relogio() + self._validade, valor)
            while len(self._itens) > self._maximo:
                self._itens.popitem(last=False)


class PainelEmailsService:
    PERIODO_MAXIMO = timedelta(days=366)
    CONSULTAS_SIMULTANEAS = 6
    MAXIMO_TEMPLATES = 10

    def __init__(self, repository: PainelEmailsRepository, cache: CacheTemporario, relogio: Relogio) -> None:
        self.repository = repository
        self.cache = cache
        self.relogio = relogio

    def hoje(self) -> date:
        return self.relogio().date()

    def listar_filtros(self) -> Payload:
        em_cache = self.cache.buscar("filtros")
        if em_cache:
            return em_cache
        resultados = self._executar_em_paralelo(
            {
                "carteiras": self.repository.listar_carteiras,
                "grupos": lambda: self.repository.listar_valores("GRUPO"),
                "canais": lambda: self.repository.listar_valores("CANAL"),
                "status": lambda: self.repository.listar_valores("STATUS"),
            }
        )
        filtros = {
            **resultados,
            "carteiras": [
                {"id": int(linha["id_cedente"]), "nome": str(linha["nm_carteira"])} for linha in resultados["carteiras"]
            ],
        }
        self.cache.guardar("filtros", filtros)
        return filtros

    def consultar_dashboard(
        self,
        inicio: date,
        fim: date,
        carteira: str | None = None,
        grupo: str | None = None,
        canal: str | None = None,
        status: str | None = None,
        include_details: bool = False,
    ) -> Payload:
        filtro = self._montar_filtro(inicio, fim, carteira, grupo, canal, status)
        chave = (filtro, include_details)
        em_cache = self.cache.buscar(chave)
        if em_cache:
            logger.info("request_id=%s etapa=cache_hit operacao=dashboard_email", get_request_id())
            return em_cache

        # A semana e o mês aparecem inteiros no gráfico, mesmo que o filtro comece no meio deles.
        semana = replace(
            filtro,
            inicio=inicio - timedelta(days=inicio.weekday()),
            fim=fim + timedelta(days=6 - fim.weekday()),
        )
        mes = replace(filtro, inicio=inicio.replace(day=1), fim=fim.replace(day=monthrange(fim.year, fim.month)[1]))
        repository = self.repository
        consultas: dict[str, Callable[[], Any]] = {
            "resumo": lambda: repository.buscar_resumo(filtro),
            "dia": lambda: repository.contar_por_dia(filtro),
            "semana": lambda: repository.contar_por_dia(semana),
            "mes": lambda: repository.contar_por_dia(mes),
            "carteira": lambda: repository.contar_por("NM_CARTEIRA", filtro),
            "grupo": lambda: repository.contar_por("GRUPO", filtro),
            "canal": lambda: repository.contar_por("CANAL", filtro),
            "status": lambda: repository.contar_por("STATUS", filtro),
            "templates": lambda: repository.contar_por("ID_TEMPLATE", filtro, self.MAXIMO_TEMPLATES),
        }
        if include_details:
            consultas["detalhes"] = lambda: repository.listar_detalhes(filtro)
        dados = self._executar_em_paralelo(consultas)

        payload = {
            "resumo": self._map_resumo(dados["resumo"]),
            "envios_por_dia": [
                {"dia": texto_data(linha["dia"]), "total_envios": int(linha["total"])} for linha in dados["dia"]
            ],
            "envios_por_semana": self._preencher_intervalo_diario(semana, dados["semana"]),
            "envios_por_mes": self._preencher_intervalo_diario(mes, dados["mes"]),
            "envios_por_carteira": self._map_contagem(dados["carteira"], "carteira"),
            "envios_por_grupo": self._map_contagem(dados["grupo"], "grupo"),
            "envios_por_canal": self._map_contagem(dados["canal"], "canal"),
            "status": self._map_contagem(dados["status"], "status", "total"),
            "templates": self._map_contagem(dados["templates"], "id_template"),
            "detalhes": [self._map_detalhe(linha) for linha in dados.get("detalhes", [])],
        }
        self.cache.guardar(chave, payload)
        return payload

    def _montar_filtro(
        self, inicio: date, fim: date, carteira: str | None, grupo: str | None, canal: str | None, status: str | None
    ) -> FiltroEnvios:
        if inicio > fim:
            raise PortalException("A data inicial não pode ser maior que a final.")
        if fim - inicio > self.PERIODO_MAXIMO:
            raise PortalException("Consulte no máximo 366 dias por vez.")
        if not (date(1900, 1, 31) <= inicio and fim <= date(9999, 1, 1)):
            raise PortalException("Período inválido.")
        id_cedente = None
        if carteira:
            if not (carteira.isascii() and carteira.isdigit() and len(carteira) <= 9):
                raise PortalException("Carteira inválida.")
            id_cedente = int(carteira)
        return FiltroEnvios(inicio, fim, id_cedente, grupo or None, canal or None, status or None)

    def _executar_em_paralelo(self, consultas: dict[str, Callable[[], Any]]) -> dict[str, Any]:
        with ThreadPoolExecutor(max_workers=self.CONSULTAS_SIMULTANEAS) as executor:
            # copy_context leva o request_id para as threads, senão o log delas fica sem dono.
            futuros = {
                nome: executor.submit(copy_context().run, self._medir, nome, consulta)
                for nome, consulta in consultas.items()
            }
            return {nome: futuro.result() for nome, futuro in futuros.items()}

    def _medir(self, nome: str, consulta: Callable[[], Any]) -> Any:
        inicio = perf_counter()
        resultado = consulta()
        logger.info(
            "request_id=%s etapa=%s duracao_ms=%.2f", get_request_id(), nome, (perf_counter() - inicio) * 1000
        )
        return resultado

    def _map_resumo(self, linha: Payload) -> Payload:
        total = int(linha.get("total_envios") or 0)
        sucesso = int(linha.get("total_sucesso") or 0)
        return {
            "total_envios": total,
            "taxa_sucesso_pct": round(100 * sucesso / total, 2) if total else 0.0,
            "taxa_erro_pct": round(100 * (total - sucesso) / total, 2) if total else 0.0,
            "tempo_medio_envio": round(float(linha.get("tempo_medio_envio") or 0), 2),
        }

    def _map_contagem(self, linhas: list[Payload], campo: str, campo_total: str = "total_envios") -> list[Payload]:
        return [{campo: str(linha["valor"] or ""), campo_total: int(linha["total"])} for linha in linhas]

    def _map_detalhe(self, linha: Payload) -> Payload:
        textos = {campo: "" if valor is None else valor for campo, valor in linha.items()}
        for campo in ("dt_inclusao", "dt_envio"):
            momento = para_datetime(linha[campo])
            textos[campo] = momento.isoformat() if momento else ""
        return textos

    def _preencher_intervalo_diario(self, filtro: FiltroEnvios, linhas: list[Payload]) -> list[Payload]:
        """Dias sem envio entram com zero, para o gráfico não pular datas."""
        totais = {texto_data(linha["dia"]): int(linha["total"]) for linha in linhas}
        dias = (filtro.inicio + timedelta(days=indice) for indice in range((filtro.fim - filtro.inicio).days + 1))
        return [{"periodo": dia.isoformat(), "total_envios": totais.get(dia.isoformat(), 0)} for dia in dias]

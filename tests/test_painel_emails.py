from datetime import date

import pytest

from src.application.services.painel_emails_service import CacheTemporario
from src.shared.request_context import get_request_id, reset_request_id, set_request_id

JANEIRO = {"inicio": "2026-01-05", "fim": "2026-01-14"}


@pytest.fixture
def painel(api, entrar):
    cabecalho = entrar("dados.demo")

    def _painel(**filtros):
        return api.get("/api/emails/dashboard", headers=cabecalho, params={**JANEIRO, **filtros})

    return _painel


def test_filtros(api, entrar):
    assert api.get("/api/emails/filtros", headers=entrar("dados.demo")).json() == {
        "carteiras": [
            {"id": 1, "nome": "Carteira Alfa"},
            {"id": 2, "nome": "Carteira Beta"},
            {"id": 4, "nome": "Carteira Delta"},
            {"id": 3, "nome": "Carteira Gama"},
        ],
        "grupos": ["GRUPO A", "GRUPO B", "GRUPO C"],
        "canais": ["ACAO", "PREVENTIVO"],
        "status": ["ERRO", "SUCESSO"],
    }


def test_totais_do_painel_fecham_entre_si(painel):
    corpo = painel().json()

    total = corpo["resumo"]["total_envios"]
    assert total > 0
    for serie in ("envios_por_dia", "envios_por_carteira", "envios_por_grupo", "envios_por_canal", "templates"):
        assert sum(item["total_envios"] for item in corpo[serie]) == total, serie
    assert sum(item["total"] for item in corpo["status"]) == total
    sucesso = next(item["total"] for item in corpo["status"] if item["status"] == "SUCESSO")
    assert corpo["resumo"]["taxa_sucesso_pct"] == round(100 * sucesso / total, 2)
    assert corpo["resumo"]["taxa_sucesso_pct"] + corpo["resumo"]["taxa_erro_pct"] == pytest.approx(100)
    assert corpo["detalhes"] == []


def test_semana_e_mes_aparecem_inteiros_com_zero_nos_dias_sem_envio(painel):
    corpo = painel(inicio="2026-01-14", fim="2026-01-14").json()

    semana = [item["periodo"] for item in corpo["envios_por_semana"]]
    assert (semana[0], semana[-1], len(semana)) == ("2026-01-12", "2026-01-18", 7)
    assert corpo["envios_por_semana"][-1]["total_envios"] == 0
    assert len(corpo["envios_por_mes"]) == 31
    assert len(corpo["envios_por_dia"]) == 1


def test_filtros_combinados_e_detalhes(painel, ambiente):
    corpo = painel(carteira="2", canal="ACAO", grupo="GRUPO A", status="SUCESSO", include_details="true").json()

    assert corpo["resumo"]["total_envios"] == len(corpo["detalhes"]) > 0
    for item in corpo["detalhes"]:
        assert (item["id_cedente"], item["canal"], item["grupo"], item["status"]) == (2, "ACAO", "GRUPO A", "SUCESSO")
    datas = [item["dt_envio"] for item in corpo["detalhes"]]
    assert datas == sorted(datas, reverse=True)
    assert "T" in datas[0]


def test_sem_datas_o_painel_mostra_hoje(api, entrar):
    corpo = api.get("/api/emails/dashboard", headers=entrar("dados.demo")).json()

    assert [item["dia"] for item in corpo["envios_por_dia"]] == ["2026-01-15"]


@pytest.mark.parametrize("filtro", ["grupo", "canal", "status"])
def test_filtro_com_sql_e_tratado_como_texto(painel, filtro):
    corpo = painel(**{filtro: "x' OR '1'='1"}).json()

    assert corpo["resumo"] == {
        "total_envios": 0,
        "taxa_sucesso_pct": 0.0,
        "taxa_erro_pct": 0.0,
        "tempo_medio_envio": 0.0,
    }


@pytest.mark.parametrize(
    "filtros",
    [
        {"carteira": "1 OR 1=1"},
        {"carteira": "²"},
        {"inicio": "2026-01-15", "fim": "2026-01-14"},
        {"inicio": "2024-01-01", "fim": "2026-01-14"},
        {"inicio": "0001-01-01", "fim": "0001-01-01"},
    ],
)
def test_filtros_invalidos(painel, filtros):
    assert painel(**filtros).status_code == 400


def test_consulta_repetida_vem_do_cache(ambiente, monkeypatch):
    servico = ambiente.container.painel_emails
    periodo = (date(2026, 1, 5), date(2026, 1, 14))
    primeira = servico.consultar_dashboard(*periodo)
    monkeypatch.setattr(servico.repository, "buscar_resumo", lambda filtro: pytest.fail("consultou o banco de novo"))

    assert servico.consultar_dashboard(*periodo) is primeira


def test_cache_vence_e_respeita_o_tamanho():
    agora = [0.0]
    cache = CacheTemporario(validade_segundos=10, maximo=2, relogio=lambda: agora[0])
    for chave in "abc":
        cache.guardar(chave, {"chave": chave})

    assert cache.buscar("a") is None
    assert cache.buscar("c") == {"chave": "c"}
    agora[0] = 10.0
    assert cache.buscar("c") is None


def test_consultas_paralelas_mantem_o_request_id(ambiente):
    token = set_request_id("abc123")
    try:
        resultado = ambiente.container.painel_emails._executar_em_paralelo({"a": get_request_id, "b": get_request_id})
    finally:
        reset_request_id(token)

    assert resultado == {"a": "abc123", "b": "abc123"}


def test_coluna_de_agrupamento_e_fixa(ambiente):
    with pytest.raises(ValueError):
        ambiente.container.painel_emails.repository.listar_valores("EMAIL_CLIENTE; DROP TABLE X")

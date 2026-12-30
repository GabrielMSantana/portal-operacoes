import re

import pytest

from src.demo.dados import DESLIGADO, USUARIOS
from src.domain.entities.colaborador_ativo import ColaboradorAtivo
from src.domain.grupos_automaticos import determinar_grupos
from src.shared.exception import IntegracaoException

ROTAS_POR_MODULO = {
    "chamados": "/api/chamados",
    "agenda": "/api/agenda/notas",
    "arquivos": "/api/arquivos?caminho=//servidor-demo/compartilhado",
    "emails": "/api/emails/filtros",
    "usuarios": "/api/gestao-usuarios/grupos",
}
LIBERADAS_SEM_LOGIN = {
    ("get", "/api/status"),
    ("post", "/api/auth/login"),
    ("post", "/api/auth/password-reset"),
    ("post", "/api/auth/password-reset/lookup"),
    ("post", "/api/auth/password-reset/confirm"),
}


@pytest.mark.parametrize(
    ("login", "modulos"),
    [
        ("admin.demo", {"chamados", "agenda", "arquivos", "emails", "usuarios"}),
        ("gestor.demo", {"chamados", "agenda", "emails"}),
        ("dados.demo", {"chamados", "arquivos", "emails"}),
        ("atendente.demo", {"chamados"}),
    ],
)
def test_cada_grupo_acessa_so_os_seus_modulos(api, entrar, login, modulos):
    cabecalho = entrar(login)

    situacoes = {nome: api.get(rota, headers=cabecalho).status_code for nome, rota in ROTAS_POR_MODULO.items()}

    assert situacoes == {nome: 200 if nome in modulos else 403 for nome in ROTAS_POR_MODULO}


def test_nenhuma_rota_de_negocio_responde_sem_login(api):
    """Percorre as rotas publicadas: uma rota nova sem autenticação quebra este teste."""
    publicadas = {
        (metodo, caminho) for caminho, metodos in api.app.openapi()["paths"].items() for metodo in metodos
    }
    protegidas = publicadas - LIBERADAS_SEM_LOGIN

    situacoes = {
        (metodo, caminho): api.request(metodo, re.sub(r"{\w+}", "1", caminho)).status_code
        for metodo, caminho in protegidas
    }

    assert publicadas > LIBERADAS_SEM_LOGIN
    assert len(protegidas) > 40
    assert {rota: situacao for rota, situacao in situacoes.items() if situacao != 401} == {}


def _permissoes(api, cabecalho):
    itens = api.get("/api/gestao-usuarios/usuarios/permissoes", headers=cabecalho).json()
    return {item["nm_login"]: item for item in itens}


def test_troca_de_grupos_vale_na_sessao_aberta_e_fica_no_log(api, entrar, ambiente):
    admin, gestor = entrar("admin.demo"), entrar("gestor.demo")
    alvo = _permissoes(api, admin)["GESTOR.DEMO"]

    resposta = api.put(
        f"/api/gestao-usuarios/usuarios/{alvo['id_usuario']}/permissoes",
        headers=admin,
        json={"email_usuario": alvo["email"], "permissoes_usuario": ["CRM", "RH"]},
    )

    assert resposta.status_code == 200
    assert _permissoes(api, admin)["GESTOR.DEMO"]["grupos"] == ["CRM", "RH"]
    assert api.get("/api/agenda/notas", headers=gestor).status_code == 403
    log = ambiente.banco.buscar_um("SELECT * FROM portal_TB_LOG_ALTERACAO_USUARIO")
    assert log["DESC_ALTERACAO"] == "GRUPO ALTERADO (GERENCIA >>> CRM, RH)"
    assert log["NM_LOGIN_ALTERACAO"] == "ADMIN.DEMO"


def test_grupo_inexistente_nao_apaga_os_atuais(api, entrar):
    admin = entrar("admin.demo")
    alvo = _permissoes(api, admin)["GESTOR.DEMO"]

    resposta = api.put(
        f"/api/gestao-usuarios/usuarios/{alvo['id_usuario']}/permissoes",
        headers=admin,
        json={"email_usuario": alvo["email"], "permissoes_usuario": ["INVENTADO"]},
    )

    assert resposta.status_code == 400
    assert _permissoes(api, admin)["GESTOR.DEMO"]["grupos"] == ["GERENCIA"]


def test_so_administrador_altera_permissoes(api, entrar):
    corpo = {"email_usuario": "gestor.demo@example.com", "permissoes_usuario": ["ADMINISTRADORES DE SISTEMA"]}

    resposta = api.put("/api/gestao-usuarios/usuarios/2/permissoes", headers=entrar("gestor.demo"), json=corpo)

    assert resposta.status_code == 403


def test_sincronizacao_cria_atualiza_e_remove(ambiente):
    resumo = ambiente.container.sincronizacao.sincronizar()

    assert resumo == {
        "colaboradores_lidos": 5,
        "usuarios_criados": 1,
        "usuarios_atualizados": 4,
        "usuarios_removidos": 1,
        "grupos_atualizados": 1,
        "usuarios_sem_login": 0,
    }
    logins = {linha["l"] for linha in ambiente.banco.buscar_todos("SELECT NM_LOGIN AS l FROM portal_TB_USUARIO")}
    assert "NOVA.DEMO" in logins and DESLIGADO.login not in logins


def test_sincronizacao_e_cancelada_se_o_diretorio_vier_vazio(ambiente):
    ambiente.diretorio.colaboradores = []

    with pytest.raises(IntegracaoException):
        ambiente.container.sincronizacao.sincronizar()

    assert ambiente.banco.buscar_um("SELECT COUNT(*) AS total FROM portal_TB_USUARIO")["total"] == 5


def test_sincronizacao_nao_mexe_em_conta_manual(ambiente):
    ambiente.banco.executar("UPDATE portal_TB_USUARIO SET TP_STATUS = 4 WHERE NM_LOGIN = 'ANTIGO.DEMO'")

    assert ambiente.container.sincronizacao.sincronizar()["usuarios_removidos"] == 0


def test_ajuste_de_grupos_e_respeitado_por_dois_dias(ambiente, relogio):
    """Sem grupo e com ajuste manual recente, a pessoa continua sem grupo; depois a regra automática volta."""
    repositorio = ambiente.container.gestao_usuarios.repository
    atendente = repositorio.buscar_por_login("ATENDENTE.DEMO")
    repositorio.substituir_grupos(atendente["id"], [], "sem grupo", "ADMIN.DEMO", relogio())

    ambiente.container.sincronizacao.sincronizar()
    assert repositorio.listar_grupos_usuario(atendente["id"]) == []

    relogio.avancar(days=2, minutes=1)
    ambiente.container.sincronizacao.sincronizar()
    assert repositorio.listar_grupos_usuario(atendente["id"]) == ["GESTAO OPERACIONAL"]


def test_segunda_sincronizacao_simultanea_e_ignorada(ambiente):
    sincronizacao = ambiente.container.sincronizacao

    with sincronizacao.repository.trava_sincronizacao():
        resumo = sincronizacao.sincronizar()

    assert set(resumo.values()) == {0}


GRUPOS = {
    "ADMINISTRADORES DE SISTEMA", "DESENVOLVIMENTO", "DIGITAL", "COORDENACAO OPERACIONAL", "CRM", "RH",
    "PLANEJAMENTO MIS DADOS", "GESTAO OPERACIONAL", "SEGURANCA INFRAESTRUTURA", "JURIDICO",
}  # fmt: skip


@pytest.mark.parametrize(
    ("funcao", "centro", "id_centro", "esperado"),
    [
        ("ANALISTA DE RH", "RH", "", {"RH"}),
        ("ANALISTA DE SISTEMAS", "DESENVOLVIMENTO", "", {"DESENVOLVIMENTO", "ADMINISTRADORES DE SISTEMA"}),
        ("ANALISTA DE SISTEMAS", "", "101", {"CRM"}),
        ("ANALISTA DE SISTEMAS", "LOGISTICA", "", set()),
        ("ASSISTENTE DE COORDENACAO", "RH", "", {"COORDENACAO OPERACIONAL"}),
        ("ANALISTA DIGITAL", "JURIDICO", "", {"DIGITAL"}),
        ("ADVOGADO(A)", "", "", {"JURIDICO"}),
        ("PORTEIRO", "TI", "", set()),
        ("", "TI", "", set()),
        ("ANALISTA FINANCEIRO", "FINANCEIRO", "", set()),  # grupo não cadastrado no portal
    ],
)
def test_grupo_automatico(funcao, centro, id_centro, esperado):
    pessoa = ColaboradorAtivo("NOME", "00000000009", "LOGIN", funcao, funcao, id_centro, centro)

    assert determinar_grupos(pessoa, GRUPOS) == esperado


def test_cpfs_da_demo_sao_invalidos():
    for colaborador, _ in USUARIOS:
        digitos = [int(digito) for digito in colaborador.cpf]
        verificador = sum(peso * digito for peso, digito in zip(range(10, 1, -1), digitos, strict=False)) * 10 % 11 % 10
        segundo = sum(peso * digito for peso, digito in zip(range(11, 1, -1), digitos, strict=False)) * 10 % 11 % 10
        assert [verificador, segundo] != digitos[9:]

from io import BytesIO
from zipfile import ZipFile

import pytest

PNG = b"\x89PNG\r\n\x1a\n" + bytes(16)
CONTROLE = (
    "Resumo original"
    "\n\n[CONTROLE_ATENDIMENTO]\nStatus atendimento: aguardando_informacoes"
    "\n\n[HISTORICO_ATENDIMENTO]\nQual é a carteira?"
)


@pytest.fixture
def abrir(api, entrar):
    def _abrir(login="atendente.demo", arquivos=(), **campos):
        dados = {"titulo": "Título", "descricao": "Descrição", "tipo_solicitacao": "outro", **campos}
        envio = [("evidencia", arquivo) for arquivo in arquivos]
        return api.post("/api/chamados", headers=entrar(login), data=dados, files=envio or None)

    return _abrir


def test_contrato_do_chamado_criado(abrir):
    resposta = abrir()

    assert resposta.status_code == 201
    assert resposta.json() == {
        "id": 8,
        "titulo": "Título",
        "descricao": "Descrição",
        "status": "open",
        "prioridade": "medium",
        "criado_em": "2026-01-15 09:00:00",
        "atualizado_em": "2026-01-15 09:00:00",
        "cpf_solicitante": "00000000004",
        "solicitante": "ARTUR AMOSTRA",
        "setor_solicitante": "OPERACOES",
        "possui_evidencia": False,
        "evidencia_nome": "",
        "evidencia_mime": "",
        "evidencia_tamanho": 0,
    }


@pytest.mark.parametrize(
    "campos", [{"titulo": "  "}, {"tipo_solicitacao": "x"}, {"prioridade": "x"}, {"titulo": "a" * 256}]
)
def test_dados_invalidos_sao_recusados(abrir, campos):
    assert abrir(**campos).status_code == 400


def test_solicitante_ve_os_proprios_e_gestor_ve_todos(api, entrar):
    proprios = api.get("/api/chamados", headers=entrar("atendente.demo")).json()
    todos = api.get("/api/chamados", headers=entrar("admin.demo")).json()

    assert {item["cpf_solicitante"] for item in proprios["itens"]} == {"00000000004"}
    assert proprios["modo_gestao"] is False and todos["modo_gestao"] is True
    assert todos["resumo"] == {"total": 7, "abertos": 3, "em_andamento": 2, "fechados": 2}


def test_chamado_de_outra_pessoa_e_negado_em_todas_as_operacoes(api, entrar, abrir):
    rota = f"/api/chamados/{abrir(arquivos=[('a.png', PNG)]).json()['id']}"
    intruso = entrar("dados.demo")

    assert api.get(f"{rota}/evidencia", headers=intruso).status_code == 403
    assert api.patch(rota, headers=intruso, json={"descricao": "x"}).status_code == 403
    assert api.delete(rota, headers=intruso).status_code == 403


def test_evidencia_unica_volta_igual_e_abre_no_navegador(api, entrar, abrir):
    criado = abrir(arquivos=[("tela cheia.png", PNG, "text/html")]).json()

    resposta = api.get(f"/api/chamados/{criado['id']}/evidencia", headers=entrar("atendente.demo"))

    assert resposta.content == PNG
    assert resposta.headers["Content-Type"] == "image/png"  # o tipo declarado (text/html) é ignorado
    assert resposta.headers["Content-Disposition"] == "inline; filename*=UTF-8''tela%20cheia.png"
    assert resposta.headers["X-Content-Type-Options"] == "nosniff"


def test_html_disfarcado_de_imagem_nao_abre_no_navegador(api, entrar, abrir):
    criado = abrir(arquivos=[("tela.png", b"<script>alert(1)</script>", "image/png")]).json()

    resposta = api.get(f"/api/chamados/{criado['id']}/evidencia", headers=entrar("atendente.demo"))

    assert resposta.headers["Content-Disposition"].startswith("attachment")


def test_varias_evidencias_viram_zip_com_nomes_seguros(api, entrar, abrir):
    arquivos = [("../../fora.txt", b"1"), ("log.txt", b"2"), ("LOG.txt", b"3")]
    criado = abrir(arquivos=arquivos).json()

    resposta = api.get(f"/api/chamados/{criado['id']}/evidencia", headers=entrar("atendente.demo"))

    assert criado["evidencia_mime"] == "application/zip"
    with ZipFile(BytesIO(resposta.content)) as pacote:
        assert {nome: pacote.read(nome) for nome in pacote.namelist()} == {
            "fora.txt": b"1",
            "log.txt": b"2",
            "LOG (2).txt": b"3",
        }


@pytest.mark.parametrize(
    ("arquivos", "situacao"),
    [
        ([("pagina.html", b"<p>")], 415),
        ([("programa.exe", b"MZ")], 415),
        ([("grande.txt", bytes(10 * 1024 * 1024 + 1))], 413),
        ([(f"{numero}.txt", b"1") for numero in range(6)], 400),
    ],
)
def test_limites_da_evidencia(abrir, arquivos, situacao):
    assert abrir(arquivos=arquivos).status_code == situacao


def test_chamado_sem_evidencia_devolve_404(api, entrar, abrir):
    criado = abrir().json()

    assert api.get(f"/api/chamados/{criado['id']}/evidencia", headers=entrar("atendente.demo")).status_code == 404


def test_gestor_altera_status_e_fechamento(api, entrar, abrir, ambiente):
    rota = f"/api/chamados/{abrir().json()['id']}"
    admin = entrar("admin.demo")

    assert api.patch(rota, headers=admin, json={"status": "closed", "prioridade": "urgent"}).json()["status"] == "closed"
    fechamento = "SELECT DT_FECHAMENTO AS f FROM chamados_TB_CHAMADO WHERE ID = 8"
    assert ambiente.banco.buscar_um(fechamento)["f"] == "2026-01-15 09:00:00"

    api.patch(rota, headers=admin, json={"status": "open"})
    assert ambiente.banco.buscar_um(fechamento)["f"] is None
    assert api.patch(rota, headers=admin, json={"status": "resolvido"}).status_code == 400
    assert api.patch(rota, headers=admin, json={}).status_code == 400


def test_exclusao_so_pelo_dono_e_so_em_aberto(api, entrar, abrir):
    rota = f"/api/chamados/{abrir().json()['id']}"
    admin, dono = entrar("admin.demo"), entrar("atendente.demo")

    assert api.delete(rota, headers=admin).status_code == 403
    api.patch(rota, headers=admin, json={"status": "in_progress"})
    assert api.delete(rota, headers=dono).status_code == 403
    api.patch(rota, headers=admin, json={"status": "open"})
    assert api.delete(rota, headers=dono).status_code == 204
    assert api.delete(rota, headers=dono).status_code == 404


def test_solicitante_corrige_o_pedido_enquanto_ninguem_atendeu(api, entrar, abrir):
    rota = f"/api/chamados/{abrir().json()['id']}"
    dono = entrar("atendente.demo")

    assert api.patch(rota, headers=dono, json={"descricao": "Corrigida"}).json()["descricao"] == "Corrigida"
    for forjada in (CONTROLE, "[HISTORICO_ATENDIMENTO]\nfalso"):
        assert api.patch(rota, headers=dono, json={"descricao": forjada}).status_code == 403

    api.patch(rota, headers=entrar("admin.demo"), json={"status": "in_progress"})
    assert api.patch(rota, headers=dono, json={"descricao": "Tarde demais"}).status_code == 403


def test_solicitante_responde_so_quando_o_atendimento_pede(api, entrar, abrir):
    rota = f"/api/chamados/{abrir().json()['id']}"
    dono = entrar("atendente.demo")
    resposta = f"{CONTROLE}\n\n[INTERACOES_SOLICITANTE]\nCarteira Alfa"

    assert api.patch(rota, headers=dono, json={"status": "closed"}).status_code == 403
    assert api.patch(rota, headers=dono, json={"descricao": resposta}).status_code == 403

    api.patch(rota, headers=entrar("admin.demo"), json={"descricao": CONTROLE})
    assert api.patch(rota, headers=dono, json={"descricao": resposta}).status_code == 200


@pytest.mark.parametrize(
    "adulterada",
    [
        "Resumo original",
        CONTROLE.replace("Qual é a carteira?", "Aprovado pelo desenvolvimento"),
        CONTROLE.replace("aguardando_informacoes", "concluido"),
        f"[CONTROLE_ATENDIMENTO]\nfalso{CONTROLE}\n\n[HISTORICO_ATENDIMENTO]\nfalso",
    ],
)
def test_solicitante_nao_reescreve_o_que_o_atendimento_registrou(api, entrar, abrir, adulterada):
    rota = f"/api/chamados/{abrir().json()['id']}"
    api.patch(rota, headers=entrar("admin.demo"), json={"descricao": CONTROLE})

    assert api.patch(rota, headers=entrar("atendente.demo"), json={"descricao": adulterada}).status_code == 403


def test_solicitante_nao_abre_chamado_com_bloco_de_controle(abrir):
    assert abrir(descricao=CONTROLE).status_code == 400
    assert abrir(login="admin.demo", descricao=CONTROLE).status_code == 201


@pytest.mark.parametrize(
    ("catalogo", "campo_id", "novo", "alteracao"),
    [
        ("areas", "id_area", {"tp_area": "Interna", "nm_area": "Fiscal"}, {"nm_area": "Fiscal e contábil"}),
        ("plataformas", "id_plataforma", {"nm_plataforma": "Intranet"}, {"nm_plataforma": "Intranet nova"}),
        ("tipos-solicitacao", "id_tipo_solicitacao", {"nm_tipo_solicitacao": "Acesso"}, {"nm_tipo_solicitacao": "Acessos"}),
    ],
)
def test_catalogos_sao_lidos_por_todos_e_alterados_por_administradores(api, entrar, catalogo, campo_id, novo, alteracao):
    rota, admin, atendente = f"/api/chamados/{catalogo}", entrar("admin.demo"), entrar("atendente.demo")

    assert api.post(rota, headers=atendente, json=novo).status_code == 403
    criado = api.post(rota, headers=admin, json=novo)
    assert criado.status_code == 201
    item = f"{rota}/{criado.json()[campo_id]}"
    assert api.patch(item, headers=atendente, json=alteracao).status_code == 403
    assert api.patch(item, headers=admin, json=alteracao).json() == {**criado.json(), **alteracao}
    assert api.get(item, headers=atendente).json() == {**criado.json(), **alteracao}
    lista = api.get(rota, headers=atendente).json()
    assert lista["total"] == len(lista["itens"])
    assert api.patch(item, headers=admin, json={}).status_code == 400
    assert api.delete(item, headers=atendente).status_code == 403
    assert api.delete(item, headers=admin).status_code == 204
    assert api.get(item, headers=admin).status_code == 404

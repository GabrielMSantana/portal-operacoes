from email import message_from_bytes, policy

import pytest

PDF = b"%PDF-1.4\nconteudo"


@pytest.fixture
def gestor(entrar):
    return entrar("gestor.demo")


@pytest.fixture
def criar(api, gestor):
    def _criar(cabecalho=None, **campos):
        return api.post("/api/agenda/notas", headers=cabecalho or gestor, json=_visita(**campos))

    return _criar


def _visita(**campos):
    return {
        "date": "2026-01-20",
        "horario_entrada": "10:00",
        "horario_saida": "11:30:00",
        "carteira": "Carteira Alfa",
        "motivo_visita": "Pauta",
        **campos,
    }


def _ultimo_email(ambiente):
    caminho = max(ambiente.pasta_emails.glob("*.eml"))
    return message_from_bytes(caminho.read_bytes(), policy=policy.default)


def test_contrato_da_visita_criada(criar):
    resposta = criar(
        pendencias=[{"descricao": "Enviar material", "responsavel": " Ana ", "status_pendencia": "qualquer"}],
        participantes=[{"tipo": "externo", "nome": "Clara"}],
    )

    assert resposta.status_code == 201
    assert resposta.json() == {
        "id": 6,
        "date": "2026-01-20",
        "horario_entrada": "10:00:00",
        "horario_saida": "11:30:00",
        "carteira": "Carteira Alfa",
        "local_visita": None,
        "motivo_visita": "Pauta",
        "status_visita": "AGENDADA",
        "resumo_visita": None,
        "o_que_foi_feito": None,
        "pendencias": [
            {
                "id": 3,
                "descricao": "Enviar material",
                "responsavel": "Ana",
                "observacao": None,
                "status_pendencia": "PENDENTE",
                "login_resolucao": None,
                "data_resolucao": None,
            }
        ],
        "observacoes": None,
        "participantes": [{"id": 11, "tipo": "EXTERNO", "nome": "Clara", "area_cargo": None, "observacao": None}],
        "login_criacao": "GESTOR.DEMO",
        "nome_criacao": "GUSTAVO EXEMPLO",
        "login_atualizacao": None,
        "login_exclusao": None,
        "login_envio_ata": None,
        "created_at": "2026-01-15 09:00:00",
        "updated_at": None,
        "data_envio_ata": None,
    }


@pytest.mark.parametrize(
    "campos",
    [
        {"date": "2026-02-30"},
        {"horario_entrada": "25:00"},
        {"status_visita": "INVENTADO"},
        {"carteira": "  "},
        {"motivo_visita": "<script>alert(1)</script>"},
        {"participantes": [{"tipo": "outro", "nome": "Clara"}]},
    ],
)
def test_dados_invalidos_sao_recusados(criar, campos):
    assert criar(**campos).status_code == 400


def test_texto_rico_perde_scripts_e_atributos(criar):
    corpo = criar(motivo_visita='<p onclick="x()">Pauta <b>nova</b></p><img src=x onerror=alert(1)>').json()

    assert corpo["motivo_visita"] == "<p>Pauta <strong>nova</strong></p>"


def test_edicao_mantem_atualiza_inclui_e_retira_pendencias(api, criar, gestor):
    visita = criar(pendencias=[{"descricao": "fica"}, {"descricao": "sai"}]).json()
    fica = visita["pendencias"][0]
    alterada = _visita(pendencias=[{"id": fica["id"], "descricao": "fica alterada"}, {"descricao": "entra"}])

    corpo = api.put(f"/api/agenda/notas/{visita['id']}", headers=gestor, json=alterada).json()

    assert [pendencia["descricao"] for pendencia in corpo["pendencias"]] == ["fica alterada", "entra"]
    assert corpo["pendencias"][0]["id"] == fica["id"]
    assert corpo["login_atualizacao"] == "GESTOR.DEMO"


def test_edicao_nao_desfaz_nem_forja_a_resolucao(api, criar, gestor):
    visita = criar(pendencias=[{"descricao": "a"}, {"descricao": "b"}]).json()
    resolvida, aberta = (pendencia["id"] for pendencia in visita["pendencias"])
    api.patch(f"/api/agenda/notas/{visita['id']}/pendencias/{resolvida}/resolver", headers=gestor)
    envio = _visita(
        pendencias=[
            {"id": resolvida, "descricao": "a", "status_pendencia": "PENDENTE"},
            {"id": aberta, "descricao": "b", "status_pendencia": "RESOLVIDA", "login_resolucao": "OUTRO"},
        ]
    )

    corpo = api.put(f"/api/agenda/notas/{visita['id']}", headers=gestor, json=envio).json()

    assert [item["status_pendencia"] for item in corpo["pendencias"]] == ["RESOLVIDA", "PENDENTE"]
    assert [item["login_resolucao"] for item in corpo["pendencias"]] == ["GESTOR.DEMO", None]


def test_pendencias_abertas_sao_so_as_do_criador(api, criar, entrar, gestor):
    admin = entrar("admin.demo")
    criar(cabecalho=admin, pendencias=[{"descricao": "do administrador"}])

    do_admin = api.get("/api/agenda/pendencias-abertas", headers=admin).json()
    do_gestor = api.get("/api/agenda/pendencias-abertas", headers=gestor).json()

    assert [item["descricao"] for item in do_admin] == ["do administrador"]
    assert len(do_gestor) == 2 and "do administrador" not in str(do_gestor)
    rota = f"/api/agenda/notas/{do_gestor[0]['agenda_id']}/pendencias/{do_gestor[0]['id']}/resolver"
    assert api.patch(rota, headers=gestor).status_code == 200
    assert api.patch(rota, headers=gestor).status_code == 404
    assert len(api.get("/api/agenda/pendencias-abertas", headers=gestor).json()) == 1


def test_pendencia_de_outra_visita_nao_e_resolvida(api, criar, gestor):
    primeira = criar(pendencias=[{"descricao": "a"}]).json()
    segunda = criar().json()

    rota = f"/api/agenda/notas/{segunda['id']}/pendencias/{primeira['pendencias'][0]['id']}/resolver"

    assert api.patch(rota, headers=gestor).status_code == 404


def test_exclusao_e_logica_e_some_das_telas(api, criar, gestor, ambiente):
    visita = criar(pendencias=[{"descricao": "a"}]).json()
    rota = f"/api/agenda/notas/{visita['id']}"

    assert api.delete(rota, headers=gestor).status_code == 204

    assert api.delete(rota, headers=gestor).status_code == 404
    assert visita["id"] not in {item["id"] for item in api.get("/api/agenda/notas", headers=gestor).json()}
    linha = ambiente.banco.buscar_um("SELECT * FROM agenda_TB_VISITA WHERE ID_VISITA = ?", [visita["id"]])
    assert (linha["STATUS_VISITA"], linha["NM_LOGIN_EXCLUSAO"]) == ("APAGADA", "GESTOR.DEMO")


def test_falha_no_meio_da_criacao_nao_deixa_visita_pela_metade(ambiente, relogio):
    repositorio = ambiente.container.agenda.repository
    antes = len(repositorio.listar())
    dados = {coluna: "x" for coluna in repositorio.COLUNAS_DADOS}

    with pytest.raises(KeyError):
        repositorio.criar({**dados, "pendencias": [{}], "participantes": []}, "GESTOR.DEMO", relogio())

    assert len(repositorio.listar()) == antes


def test_ata_vai_com_pdf_anexos_e_registro_do_envio(api, criar, gestor, ambiente):
    visita = criar(carteira="Alfa <b>& Cia</b>").json()

    resposta = api.post(
        f"/api/agenda/notas/{visita['id']}/enviar-ata",
        headers=gestor,
        data={"html": "<h1>Ata</h1>", "destinatarios": "A@example.com; b@example.com,a@example.com"},
        files=[("pdf_ata", ("ata.pdf", PDF)), ("arquivos", ("planilha.xlsx", b"dados"))],
    )

    assert resposta.json() == {
        "mensagem": "Ata enviada com sucesso.",
        "destino": "destinatários selecionados",
        "total_destinatarios": 2,
        "enviado_em": "2026-01-15 09:00:00",
        "enviado_em_formatado": "15/01/2026 09:00",
    }
    email = _ultimo_email(ambiente)
    assert email["To"] == "a@example.com, b@example.com"
    assert "Alfa &lt;b&gt;&amp; Cia&lt;/b&gt;" in email.get_body(("html",)).get_content()
    anexos = {anexo.get_filename(): anexo.get_content() for anexo in email.iter_attachments()}
    assert anexos == {f"ata-reuniao-{visita['id']}.pdf": PDF, "planilha.xlsx": b"dados"}
    listada = next(item for item in api.get("/api/agenda/notas", headers=gestor).json() if item["id"] == visita["id"])
    assert (listada["login_envio_ata"], listada["data_envio_ata"]) == ("GESTOR.DEMO", "2026-01-15 09:00:00")


def test_sem_destinatario_a_ata_vai_para_a_lista_padrao(api, gestor, ambiente):
    resposta = api.post("/api/agenda/notas/1/enviar-ata", headers=gestor, data={"html": "<p>Ata</p>"})

    assert resposta.json()["destino"] == "diretoria/gerência"
    assert _ultimo_email(ambiente)["To"] == "diretoria@example.com"


@pytest.mark.parametrize(
    ("dados", "arquivos", "situacao"),
    [
        ({"destinatarios": "sem-arroba"}, None, 400),
        ({"destinatarios": ",".join(f"p{numero}@example.com" for numero in range(21))}, None, 400),
        ({}, [("pdf_ata", ("ata.pdf", b"<html>"))], 415),
        ({}, [("arquivos", ("programa.exe", b"MZ"))], 415),
        ({}, [("arquivos", (f"{numero}.txt", b"1")) for numero in range(6)], 400),
    ],
)
def test_envio_invalido_nao_manda_email(api, gestor, ambiente, dados, arquivos, situacao):
    resposta = api.post(
        "/api/agenda/notas/1/enviar-ata", headers=gestor, data={"html": "<p>Ata</p>", **dados}, files=arquivos
    )

    assert resposta.status_code == situacao
    assert not list(ambiente.pasta_emails.glob("*"))


def test_pdfs_sao_entregues_como_download(api, gestor):
    ata = api.post("/api/agenda/notas/1/ata-pdf", headers=gestor, json={"html": "<p>x</p>"})
    relatorio = api.post("/api/agenda/relatorio-pdf", headers=gestor, json={"html": "<table><tr><td>Alfa</td></tr></table>"})

    for resposta, nome in ((ata, "ata-reuniao-1.pdf"), (relatorio, "relatorio-visitas.pdf")):
        assert resposta.headers["Content-Type"] == "application/pdf"
        assert resposta.headers["Content-Disposition"] == f"attachment; filename*=UTF-8''{nome}"
        assert resposta.content.startswith(b"%PDF-")
    assert api.post("/api/agenda/notas/999/ata-pdf", headers=gestor, json={"html": "x"}).status_code == 404


def test_carteiras(api, gestor):
    corpo = api.get("/api/agenda/carteiras", headers=gestor).json()

    assert corpo[0] == {"id_cedente": 1, "nome_cedente": "Carteira Alfa"}

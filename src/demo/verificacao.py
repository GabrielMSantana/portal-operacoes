"""Percorre o portal de ponta a ponta sem subir servidor. É o que o CI executa."""

import re
from datetime import datetime, timedelta
from email import message_from_bytes, policy
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from src.app import criar_app
from src.config.settings import ConfigApi
from src.demo.ambiente import AmbienteDemo, montar_demo
from src.demo.dados import RAIZ_ARQUIVOS, SENHA_DEMO

INICIO = datetime(2026, 1, 15, 9, 0)
PNG = b"\x89PNG\r\n\x1a\n" + bytes(32)


class RelogioFixo:
    """O tempo só anda quando mandam: a saída é sempre igual e nada espera de verdade."""

    def __init__(self, agora: datetime) -> None:
        self.agora = agora

    def __call__(self) -> datetime:
        return self.agora

    def avancar(self, **intervalo: float) -> None:
        self.agora += timedelta(**intervalo)


class Verificacao:
    def __init__(self, api: TestClient, ambiente: AmbienteDemo, relogio: RelogioFixo) -> None:
        self.api = api
        self.ambiente = ambiente
        self.relogio = relogio
        self.falhas = 0

    def executar(self) -> int:
        for titulo, etapa in (
            ("Autenticação", self.autenticacao),
            ("Permissões", self.permissoes),
            ("Chamados", self.chamados),
            ("Agenda", self.agenda),
            ("Arquivos", self.arquivos),
            ("Painel de e-mails", self.painel),
            ("Usuários", self.usuarios),
        ):
            print(f"\n{titulo}")
            etapa()
        print("\nVerificação concluída: " + (f"{self.falhas} falha(s)." if self.falhas else "tudo certo."))
        return 1 if self.falhas else 0

    def autenticacao(self) -> None:
        self.conferir("rota de negócio sem token", self.api.get("/api/chamados").status_code, 401)
        self.conferir("senha errada", self.entrar("admin.demo", "errada").status_code, 401)
        cabecalho = self.cabecalho("admin.demo")
        self.conferir("sessão válida", self.api.get("/api/auth/me", headers=cabecalho).status_code, 200)
        self.relogio.avancar(minutes=31)
        self.conferir("sessão parada há 31 minutos", self.api.get("/api/auth/me", headers=cabecalho).status_code, 401)

        cpf = {"cpf": "000.000.000-04"}
        conhecido = self.api.post("/api/auth/password-reset", json=cpf).json()
        desconhecido = self.api.post("/api/auth/password-reset", json={"cpf": "999.999.999-99"}).json()
        self.conferir("recuperação não revela se o CPF existe", conhecido == desconhecido, True)
        token = re.search(r">(\d{6})<", self.ultimo_email().get_body(("html",)).get_content())
        dados = {"token": token[1] if token else "", "nova_senha": "Nova#2026", "confirmacao_nova_senha": "Nova#2026"}
        resposta = self.api.post("/api/auth/password-reset/confirm", json={**cpf, **dados})
        self.conferir("senha redefinida com o token do e-mail", resposta.status_code, 200)
        self.conferir("login com a senha nova", self.entrar("atendente.demo", "Nova#2026").status_code, 200)

    def permissoes(self) -> None:
        rotas = {
            "chamados": "/api/chamados",
            "agenda": "/api/agenda/notas",
            "arquivos": f"/api/arquivos?caminho={RAIZ_ARQUIVOS}",
            "e-mails": "/api/emails/filtros",
            "usuários": "/api/gestao-usuarios/grupos",
        }
        esperado = {
            "admin.demo": "chamados, agenda, arquivos, e-mails, usuários",
            "gestor.demo": "chamados, agenda, e-mails",
            "dados.demo": "chamados, arquivos, e-mails",
            "atendente.demo": "chamados",
        }
        for login, modulos in esperado.items():
            cabecalho = self.cabecalho(login)
            liberados = [nome for nome, rota in rotas.items() if self.api.get(rota, headers=cabecalho).status_code == 200]
            self.conferir(login, ", ".join(liberados), modulos)

    def chamados(self) -> None:
        atendente = self.cabecalho("atendente.demo")
        criado = self.api.post(
            "/api/chamados",
            headers=atendente,
            data={"titulo": "Tela travada", "descricao": "Ao abrir o relatório.", "tipo_solicitacao": "outro"},
            files=[("evidencia", ("tela.png", PNG, "image/png")), ("evidencia", ("log.txt", b"erro 42", "text/plain"))],
        ).json()
        self.conferir("chamado com duas evidências", criado.get("evidencia_nome"), "evidencias-chamado.zip")
        rota = f"/api/chamados/{criado['id']}"
        proprios = self.api.get("/api/chamados", headers=atendente).json()
        self.conferir("atendente vê só os próprios", {item["solicitante"] for item in proprios["itens"]}, {"ARTUR AMOSTRA"})
        self.conferir(
            "outro usuário não baixa a evidência",
            self.api.get(f"{rota}/evidencia", headers=self.cabecalho("gestor.demo")).status_code,
            403,
        )
        admin = self.cabecalho("admin.demo")
        todos = self.api.get("/api/chamados", headers=admin).json()
        self.conferir("administrador vê todos", todos["resumo"]["total"], 8)
        alterado = self.api.patch(rota, headers=admin, json={"status": "in_progress"}).json()
        self.conferir("atendimento iniciado", alterado["status"], "in_progress")
        self.conferir(
            "solicitante não exclui em andamento", self.api.delete(rota, headers=atendente).status_code, 403
        )

    def agenda(self) -> None:
        gestor = self.cabecalho("gestor.demo")
        visita = {
            "date": "2026-01-20",
            "horario_entrada": "10:00",
            "horario_saida": "11:00",
            "carteira": "Carteira Alfa",
            "motivo_visita": "Revisão <b>mensal</b><script>alert(1)</script>",
            "pendencias": [{"descricao": "Enviar o material"}],
            "participantes": [{"tipo": "externo", "nome": "Clara Cliente"}],
        }
        criada = self.api.post("/api/agenda/notas", headers=gestor, json=visita).json()
        self.conferir("texto rico sanitizado", criada["motivo_visita"], "Revisão <strong>mensal</strong>")
        pendencia = criada["pendencias"][0]["id"]
        resolvida = self.api.patch(
            f"/api/agenda/notas/{criada['id']}/pendencias/{pendencia}/resolver", headers=gestor
        ).json()
        self.conferir("pendência resolvida", resolvida["pendencias"][0]["status_pendencia"], "RESOLVIDA")
        envio = self.api.post(
            f"/api/agenda/notas/{criada['id']}/enviar-ata",
            headers=gestor,
            data={"html": "<h1>Ata</h1>", "destinatarios": "cliente@example.com"},
        ).json()
        self.conferir("destinatários da ata", envio.get("total_destinatarios"), 1)
        anexos = [anexo.get_filename() for anexo in self.ultimo_email().iter_attachments()]
        self.conferir("PDF anexado ao e-mail", anexos, [f"ata-reuniao-{criada['id']}.pdf"])

    def arquivos(self) -> None:
        dados = self.cabecalho("dados.demo")
        enviado = self.api.post(
            "/api/arquivos/upload",
            headers=dados,
            data={"pasta_destino": f"{RAIZ_ARQUIVOS}/Entrada"},
            files=[("arquivos", ("carga.csv", b"id;valor\n1;10\n", "text/csv"))],
        )
        self.conferir("upload", enviado.status_code, 201)
        baixado = self.baixar(f"{RAIZ_ARQUIVOS}/Entrada/carga.csv", dados)
        self.conferir("download igual ao enviado", baixado.content, b"id;valor\n1;10\n")
        self.conferir("saída da raiz com ..", self.baixar(f"{RAIZ_ARQUIVOS}/../../portal.db", dados).status_code, 400)
        self.conferir("outro compartilhamento", self.baixar("//servidor-demo/c$/segredo.txt", dados).status_code, 400)
        tabela = self.ambiente.banco.dialeto.tabela("portal", "TB_LOG_ARQUIVO")
        eventos = self.ambiente.banco.buscar_todos(f"SELECT TP_OPERACAO AS tipo, NM_ARQUIVO AS nome FROM {tabela}")
        self.conferir(
            "auditoria", [f"{evento['tipo']} {evento['nome']}" for evento in eventos],
            ["UPLOAD carga.csv", "DOWNLOAD carga.csv"],
        )  # fmt: skip

    def painel(self) -> None:
        dados = self.cabecalho("dados.demo")
        periodo = {"inicio": "2026-01-01", "fim": "2026-01-15"}
        geral = self.api.get("/api/emails/dashboard", headers=dados, params=periodo).json()
        soma = sum(item["total_envios"] for item in geral["envios_por_carteira"])
        self.conferir("carteiras somam o total", soma, geral["resumo"]["total_envios"])
        self.conferir("dias no gráfico semanal (3 semanas inteiras)", len(geral["envios_por_semana"]), 21)
        injecao = {**periodo, "grupo": "X' OR '1'='1"}
        resposta = self.api.get("/api/emails/dashboard", headers=dados, params=injecao).json()
        self.conferir("envios achados por um filtro com SQL", resposta["resumo"]["total_envios"], 0)
        resumo = geral["resumo"]
        print(
            f"     {resumo['total_envios']} envios, {resumo['taxa_sucesso_pct']}% com sucesso, "
            f"{resumo['tempo_medio_envio']} s em média"
        )

    def usuarios(self) -> None:
        admin = self.cabecalho("admin.demo")
        resumo = self.ambiente.container.sincronizacao.sincronizar()
        self.conferir("sincronização cria quem entrou", resumo["usuarios_criados"], 1)
        self.conferir("sincronização remove quem saiu", resumo["usuarios_removidos"], 1)
        usuarios = {
            item["nm_login"]: item
            for item in self.api.get("/api/gestao-usuarios/usuarios/permissoes", headers=admin).json()
        }
        self.conferir("grupo escolhido pela função", usuarios["NOVA.DEMO"]["grupos"], ["FINANCEIRO"])
        gestor = self.cabecalho("gestor.demo")
        self.api.put(
            f"/api/gestao-usuarios/usuarios/{usuarios['GESTOR.DEMO']['id_usuario']}/permissoes",
            headers=admin,
            json={"email_usuario": "gestor.demo@example.com", "permissoes_usuario": ["RH"]},
        )
        resposta = self.api.get("/api/agenda/notas", headers=gestor)
        self.conferir("acesso retirado vale na mesma sessão", resposta.status_code, 403)

    def conferir(self, descricao: str, obtido: Any, esperado: Any) -> None:
        certo = obtido == esperado
        self.falhas += not certo
        detalhe = "" if certo else f" (esperado {esperado!r})"
        texto = ", ".join(map(str, obtido)) if isinstance(obtido, (list, set)) else obtido
        if isinstance(obtido, (bool, bytes)):
            texto = "sim" if obtido else "não"
        print(f"  [{'ok' if certo else 'FALHOU'}] {descricao}: {texto}{detalhe}")

    def entrar(self, login: str, senha: str) -> Any:
        return self.api.post("/api/auth/login", json={"username": login, "password": senha})

    def cabecalho(self, login: str) -> dict[str, str]:
        senha = "Nova#2026" if login == "atendente.demo" else SENHA_DEMO
        return {"Authorization": f"Bearer {self.entrar(login, senha).json()['token']}"}

    def baixar(self, caminho: str, cabecalho: dict[str, str]) -> Any:
        return self.api.get("/api/arquivos/download", headers=cabecalho, params={"caminho_arquivo": caminho})

    def ultimo_email(self) -> Any:
        caminho = max(self.ambiente.pasta_emails.glob("*.eml"))
        return message_from_bytes(caminho.read_bytes(), policy=policy.default)


def verificar(pasta: Path) -> int:
    relogio = RelogioFixo(INICIO)
    # PDF em Python puro: o resultado não depende de haver um navegador na máquina.
    ambiente = montar_demo(pasta, relogio, navegador_pdf="nunca")
    print("Portal de Operações: verificação da demo")
    with TestClient(criar_app(ambiente.container, ConfigApi())) as api:
        return Verificacao(api, ambiente, relogio).executar()

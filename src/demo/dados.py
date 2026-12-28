"""Dados sintéticos da demo. Nenhum nome, CPF, e-mail ou carteira é real.

Os CPFs são inválidos de propósito (00000000001...). Tudo é calculado a partir da
data de referência, então a mesma data gera sempre os mesmos dados.
"""

import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path
from random import Random

from src.application.ports.usuarios import ProtetorSenha
from src.domain.entities.colaborador_ativo import ColaboradorAtivo
from src.domain.status_usuario import STATUS_USUARIO_ATIVO
from src.infrastructure.databases.banco import Banco, Transacao

SENHA_DEMO = "demo1234"
SERVIDOR = "servidor-demo"
COMPARTILHAMENTO = "compartilhado"
RAIZ_ARQUIVOS = f"//{SERVIDOR}/{COMPARTILHAMENTO}"
DIAS_DE_ENVIOS = 60

GRUPOS = (
    "ADMINISTRADORES DE SISTEMA", "DESENVOLVIMENTO", "DIGITAL", "GESTAO OPERACIONAL", "COORDENACAO OPERACIONAL",
    "SEGURANCA INFRAESTRUTURA", "MARKETING", "PLANEJAMENTO MIS DADOS", "RH", "ADMINISTRATIVO", "CONTROL DESK", "CRM",
    "DIRETORIA", "GERENCIA", "FINANCEIRO", "JURIDICO", "QUALIDADE",
)  # fmt: skip
CARTEIRAS = ((1, "Carteira Alfa"), (2, "Carteira Beta"), (3, "Carteira Gama"), (4, "Carteira Delta"))

# (colaborador, grupo no portal)
USUARIOS = (
    (
        ColaboradorAtivo(
            "ADRIANA MODELO", "00000000001", "ADMIN.DEMO", "ANALISTA DE SISTEMAS", "ANALISTA DE SISTEMAS",
            "100", "DESENVOLVIMENTO", "", "admin.demo@example.com",
        ),
        "ADMINISTRADORES DE SISTEMA",
    ),
    (
        ColaboradorAtivo(
            "GUSTAVO EXEMPLO", "00000000002", "GESTOR.DEMO", "GERENTE DE OPERACOES", "GERENTE DE OPERACOES",
            "110", "OPERACOES", "", "gestor.demo@example.com",
        ),
        "GERENCIA",
    ),
    (
        ColaboradorAtivo(
            "DANIELA TESTE", "00000000003", "DADOS.DEMO", "ANALISTA DE MIS", "ANALISTA DE MIS",
            "102", "MIS", "", "dados.demo@example.com",
        ),
        "PLANEJAMENTO MIS DADOS",
    ),
    (
        ColaboradorAtivo(
            "ARTUR AMOSTRA", "00000000004", "ATENDENTE.DEMO", "SUPERVISOR(A) DE OPERACOES",
            "SUPERVISOR(A) DE OPERACOES", "110", "OPERACOES", "", "atendente.demo@example.com",
        ),
        "GESTAO OPERACIONAL",
    ),
)  # fmt: skip
# Tem conta no portal, mas já saiu do diretório: a sincronização remove.
DESLIGADO = ColaboradorAtivo(
    "SAMUEL SAIDA", "00000000005", "ANTIGO.DEMO", "ANALISTA DE RH", "ANALISTA DE RH", "120", "RH", "",
    "antigo.demo@example.com",
)  # fmt: skip
# Está no diretório e ainda não tem conta: a sincronização cria e escolhe o grupo.
CONTRATADA = ColaboradorAtivo(
    "NADIA NOVATA", "00000000006", "NOVA.DEMO", "ANALISTA FINANCEIRO", "ANALISTA FINANCEIRO", "130", "FINANCEIRO", "",
    "nova.demo@example.com",
)  # fmt: skip


def colaboradores_do_diretorio() -> list[ColaboradorAtivo]:
    return [*(colaborador for colaborador, _ in USUARIOS), CONTRATADA]


def semear_banco(banco: Banco, senhas: ProtetorSenha, referencia: datetime) -> None:
    with banco.transacao() as transacao:
        _semear_usuarios(banco, transacao, senhas, referencia)
        _semear_catalogos(banco, transacao)
        _semear_chamados(banco, transacao, referencia)
        _semear_agenda(banco, transacao, referencia)
        _semear_envios(banco, transacao, referencia.date())


def semear_arquivos(base: Path, referencia: datetime) -> None:
    arquivos = {
        "Relatorios/2026/painel-mensal.csv": "carteira;envios\nCarteira Alfa;120\nCarteira Beta;95\n",
        "Relatorios/2026/resumo-diario.txt": "Resumo diário fictício do Portal de Operações.\n",
        "Relatorios/leia-me.txt": "Pasta de exemplo. Todos os dados são sintéticos.\n",
        "Modelos/modelo-carga.csv": "id;nome;valor\n1;Registro de exemplo;10,00\n",
        "Entrada/retorno-exemplo.csv": "protocolo;situacao\n1001;processado\n1002;pendente\n",
    }
    raiz = base / SERVIDOR / COMPARTILHAMENTO
    for indice, (nome, conteudo) in enumerate(arquivos.items()):
        caminho = raiz / nome
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(conteudo, encoding="utf-8", newline="\n")
        momento = (referencia - timedelta(days=indice, hours=indice)).timestamp()
        os.utime(caminho, (momento, momento))


def _inserir(banco: Banco, transacao: Transacao, schema: str, tabela: str, coluna_id: str, dados: dict) -> int:
    sql = banco.dialeto.inserir(banco.dialeto.tabela(schema, tabela), list(dados), coluna_id)
    return transacao.inserir(sql, list(dados.values()))


def _semear_usuarios(banco: Banco, transacao: Transacao, senhas: ProtetorSenha, referencia: datetime) -> None:
    ids_grupos = {
        nome: _inserir(banco, transacao, "portal", "TB_GRUPO", "ID", {"NM_GRUPO": nome}) for nome in GRUPOS
    }
    for colaborador, grupo in (*USUARIOS, (DESLIGADO, "RH")):
        id_usuario = _inserir(
            banco,
            transacao,
            "portal",
            "TB_USUARIO",
            "ID",
            {
                "NM_LOGIN": colaborador.login,
                "SENHA_HASH": senhas.gerar_hash(SENHA_DEMO),
                "NM_COLABORADOR": colaborador.nome,
                "NU_CPF_COLABORADOR": colaborador.cpf,
                "NM_FUNCAO": colaborador.nm_funcao,
                "DESC_FUNCAO": colaborador.desc_funcao,
                "CENTRO_CUSTO": colaborador.centro_custo,
                "EMAIL": colaborador.email,
                "TP_STATUS": STATUS_USUARIO_ATIVO,
                "DT_CRIACAO": referencia,
                "DT_ATUALIZACAO": referencia,
            },
        )
        tabela = banco.dialeto.tabela("portal", "TB_USUARIO_GRUPO")
        transacao.executar(
            f"INSERT INTO {tabela} (ID_USUARIO, ID_GRUPO) VALUES (?, ?)", [id_usuario, ids_grupos[grupo]]
        )


def _semear_catalogos(banco: Banco, transacao: Transacao) -> None:
    for tipo, nome in (("Interna", "Atendimento"), ("Interna", "Planejamento"), ("Externa", "Cliente")):
        _inserir(banco, transacao, "chamados", "TB_AREA", "ID_AREA", {"TP_AREA": tipo, "NM_AREA": nome})
    for nome in ("Portal de Operações", "Discador", "CRM", "Relatórios"):
        _inserir(banco, transacao, "chamados", "TB_PLATAFORMA", "ID_PLATAFORMA", {"NM_PLATAFORMA": nome})
    for nome in ("Transferência de arquivo", "Carga", "Outro"):
        _inserir(
            banco,
            transacao,
            "chamados",
            "TB_TIPO_SOLICITACAO",
            "ID_TIPO_SOLICITACAO",
            {"NM_TIPO_SOLICITACAO": nome},
        )
    carteiras = banco.dialeto.tabela("agenda", "TB_CARTEIRA_VISITA")
    transacao.executar_varios(f"INSERT INTO {carteiras} (ID_CEDENTE, CARTEIRA) VALUES (?, ?)", CARTEIRAS)


def _semear_chamados(banco: Banco, transacao: Transacao, referencia: datetime) -> None:
    aguardando = (
        "Incluir a coluna de protocolo no relatório diário."
        "\n\n[CONTROLE_ATENDIMENTO]\nStatus atendimento: aguardando_informacoes\nResponsável: Adriana Modelo"
        "\n\n[HISTORICO_ATENDIMENTO]\nFalta informar de qual carteira é o relatório."
    )
    pessoas = [colaborador for colaborador, _ in USUARIOS]
    linhas = (
        # título, descrição, tipo, status, prioridade, solicitante, dias atrás
        ("Relatório diário sem protocolo", aguardando, "outro", "in_progress", "high", pessoas[3], 2),
        ("Carga de contatos da Carteira Alfa", "Carregar a planilha de contatos.", "carga", "open", "medium", pessoas[3], 1),
        ("Liberar pasta de modelos", "Copiar os modelos novos.", "transferencia_arquivo", "closed", "low", pessoas[3], 12),
        ("Painel não atualiza após o almoço", "Dados param às 13h.", "outro", "in_progress", "urgent", pessoas[2], 3),
        ("Nova carteira no painel de e-mails", "Incluir a Carteira Delta.", "carga", "open", "medium", pessoas[2], 5),
        ("Agenda: incluir visitas recorrentes", "Repetir visitas mensais.", "outro", "open", "low", pessoas[1], 7),
        ("Enviar retorno de janeiro", "Disponibilizar o retorno.", "transferencia_arquivo", "closed", "medium", pessoas[1], 20),
    )  # fmt: skip
    for titulo, descricao, tipo, status, prioridade, pessoa, dias in linhas:
        abertura = referencia - timedelta(days=dias, hours=dias % 5)
        _inserir(
            banco,
            transacao,
            "chamados",
            "TB_CHAMADO",
            "ID",
            {
                "TITULO": titulo,
                "DESCRICAO": descricao,
                "TIPO_SOLICITACAO": tipo,
                "STATUS": status,
                "PRIORIDADE": prioridade,
                "SOLICITANTE_CPF": pessoa.cpf,
                "SOLICITANTE_NOME": pessoa.nome,
                "SOLICITANTE_SETOR": pessoa.centro_custo,
                "DT_ABERTURA": abertura,
                "DT_ATUALIZACAO": abertura + timedelta(hours=3),
                "DT_FECHAMENTO": abertura + timedelta(hours=3) if status == "closed" else None,
            },
        )


def _semear_agenda(banco: Banco, transacao: Transacao, referencia: datetime) -> None:
    visitas = (
        # dias a partir de hoje, entrada, saída, carteira, local, pauta, status
        (-15, "10:00", "11:00", "Carteira Gama", "Videoconferência", "Alinhamento do trimestre", "REALIZADA"),
        (-6, "14:00", "15:30", "Carteira Alfa", "Sala de reunião 1", "Revisão dos <strong>indicadores</strong>", "REALIZADA"),
        (0, "16:00", "17:00", "Carteira Beta", "Videoconferência", "Acompanhamento semanal", "AGENDADA"),
        (3, "09:00", "10:30", "Carteira Delta", "Escritório do cliente", "Apresentação da nova régua", "AGENDADA"),
        (8, "15:00", "16:00", "Carteira Alfa", "Sala de reunião 2", "Planejamento do mês", "REAGENDADA"),
    )  # fmt: skip
    for dias, entrada, saida, carteira, local, pauta, status in visitas:
        realizada = status == "REALIZADA"
        visita_id = _inserir(
            banco,
            transacao,
            "agenda",
            "TB_VISITA",
            "ID_VISITA",
            {
                "DIA": (referencia + timedelta(days=dias)).date(),
                "HORARIO_ENTRADA": f"{entrada}:00",
                "HORARIO_SAIDA": f"{saida}:00",
                "CARTEIRA": carteira,
                "LOCAL_VISITA": local,
                "MOTIVO_VISITA": pauta,
                "STATUS_VISITA": status,
                "RESUMO_VISITA": "Resultados do período apresentados e comentados." if realizada else None,
                "O_QUE_FOI_FEITO": "<ul><li>Metas revisadas</li><li>Próximos passos definidos</li></ul>"
                if realizada
                else None,
                "NM_LOGIN_CRIACAO": "GESTOR.DEMO",
                "DT_CRIACAO": referencia - timedelta(days=20),
                "FL_ATIVO": 1,
            },
        )
        pendencias = [("Enviar os números consolidados", "Daniela Teste")] if realizada else []
        for descricao, responsavel in pendencias:
            _inserir(
                banco,
                transacao,
                "agenda",
                "TB_VISITA_PENDENCIA",
                "ID_PENDENCIA",
                {
                    "ID_VISITA": visita_id,
                    "DESCRICAO": descricao,
                    "RESPONSAVEL": responsavel,
                    "STATUS_PENDENCIA": "PENDENTE",
                    "DT_CRIACAO": referencia + timedelta(days=dias),
                    "FL_ATIVO": 1,
                },
            )
        for tipo, nome, cargo in (
            ("INTERNO", "Gustavo Exemplo", "Gerência"),
            ("EXTERNO", "Clara Cliente", "Relacionamento"),
        ):
            _inserir(
                banco,
                transacao,
                "agenda",
                "TB_VISITA_PARTICIPANTE",
                "ID_PARTICIPANTE",
                {"ID_VISITA": visita_id, "TIPO_PARTICIPANTE": tipo, "NOME": nome, "AREA_CARGO": cargo, "FL_ATIVO": 1},
            )


def _semear_envios(banco: Banco, transacao: Transacao, hoje: date) -> None:
    sorteio = Random(42)
    colunas = (
        "ID_CLIENTE", "ID_CEDENTE", "NM_CARTEIRA", "GRUPO", "CANAL", "EMAIL_CLIENTE", "EMAIL_EMPRESA", "ID_TEMPLATE",
        "VARIAVEIS_JSON", "STATUS", "DT_INCLUSAO", "DT_ENVIO",
    )  # fmt: skip
    linhas = []
    for dias in range(DIAS_DE_ENVIOS, -1, -1):
        dia = hoje - timedelta(days=dias)
        for id_carteira, carteira in CARTEIRAS:
            # Menos volume no fim de semana, como em uma operação de verdade.
            quantidade = sorteio.randint(2, 4) if dia.weekday() >= 5 else sorteio.randint(8, 18)
            for _ in range(quantidade):
                id_cliente = sorteio.randint(10_000, 99_999)
                canal = sorteio.choice(("PREVENTIVO", "ACAO"))
                inclusao = datetime(dia.year, dia.month, dia.day, 8) + timedelta(seconds=sorteio.randint(0, 30_000))
                linhas.append(
                    (
                        id_cliente,
                        id_carteira,
                        carteira,
                        sorteio.choice(("GRUPO A", "GRUPO B", "GRUPO C")),
                        canal,
                        f"cliente{id_cliente}@example.com",
                        "atendimento@example.com",
                        f"modelo-{canal.lower()}-{sorteio.randint(1, 3)}",
                        json.dumps({"nome": f"Cliente {id_cliente}"}, ensure_ascii=False),
                        "SUCESSO" if sorteio.random() < 0.93 else "ERRO",
                        inclusao,
                        inclusao + timedelta(seconds=sorteio.randint(5, 240)),
                    )
                )
    tabela = banco.dialeto.tabela("email", "TB_FILA_DISPARO")
    marcadores = ", ".join("?" for _ in colunas)
    transacao.executar_varios(f"INSERT INTO {tabela} ({', '.join(colunas)}) VALUES ({marcadores})", linhas)

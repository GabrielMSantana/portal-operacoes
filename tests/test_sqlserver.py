"""O SQL Server não roda nos testes: aqui um cursor falso confere o que seria enviado a ele.

As queries são as mesmas dos outros testes (que rodam em SQLite); muda só o dialeto.
"""

import re
from contextlib import nullcontext
from datetime import date, datetime

import pytest

from src.application.ports.emails import FiltroEnvios
from src.config.settings import ConfigSqlServer
from src.domain.entities.arquivo import EventoAuditoriaArquivo
from src.domain.entities.colaborador_ativo import ColaboradorAtivo
from src.infrastructure.databases.banco import Banco
from src.infrastructure.databases.dialeto import DialetoSqlServer
from src.infrastructure.databases.sqlserver import BancoSqlServer, montar_string_conexao
from src.infrastructure.repositories.agenda_repository import SqlAgendaRepository
from src.infrastructure.repositories.auditoria_arquivos_repository import SqlAuditoriaArquivosRepository
from src.infrastructure.repositories.chamados_repository import (
    SqlChamadosRepository,
    repositorio_areas,
    repositorio_plataformas,
    repositorio_tipos_solicitacao,
)
from src.infrastructure.repositories.gestao_usuario_repository import SqlGestaoUsuarioRepository
from src.infrastructure.repositories.painel_emails_repository import SqlPainelEmailsRepository
from src.infrastructure.repositories.recuperacao_senha_repository import SqlRecuperacaoSenhaRepository
from src.infrastructure.repositories.sessao_repository import SqlSessaoRepository

AGORA = datetime(2026, 1, 15, 9, 0)
MARCA = "x'; DROP TABLE portal.TB_USUARIO; --"
PESSOA = ColaboradorAtivo(MARCA, MARCA, MARCA, MARCA, MARCA, MARCA, MARCA, MARCA, MARCA)
FILTRO = FiltroEnvios(date(2026, 1, 1), date(2026, 1, 15), 1, MARCA, MARCA, MARCA)
VISITA = {
    **dict.fromkeys(SqlAgendaRepository.COLUNAS_DADOS, MARCA),
    "pendencias": [
        {"id": 1, "descricao": MARCA, "responsavel": MARCA, "observacao": MARCA, "status_pendencia": "PENDENTE"},
        {"id": None, "descricao": MARCA, "responsavel": None, "observacao": None, "status_pendencia": "PENDENTE"},
    ],
    "participantes": [{"tipo": "INTERNO", "nome": MARCA, "area_cargo": MARCA, "observacao": MARCA}],
}
CHAMADO = dict.fromkeys(
    ("titulo", "descricao", "tipo_solicitacao", "prioridade", "cpf_solicitante", "solicitante", "setor_solicitante"), MARCA
)


class ConexaoFalsa:
    """Devolve uma linha com o valor 1 em toda consulta e guarda os comandos."""

    def __init__(self, erro=None):
        self.comandos, self.eventos, self.erro = [], [], erro
        self.rowcount = 1
        self.description = [(nome,) for nome in ("id", "visita_id", "nm_grupo", "valor", "dt_acesso")]

    def cursor(self):
        return self

    def execute(self, sql, parametros=()):
        self.comandos.append((sql, tuple(parametros)))
        if self.erro:
            raise self.erro
        return self

    def executemany(self, sql, lista):
        for parametros in lista:
            self.execute(sql, parametros)

    def fetchall(self):
        return [(1, 1, "RH", "x", AGORA)]

    def fetchone(self):
        return (0,)

    def commit(self):
        self.eventos.append("commit")

    def rollback(self):
        self.eventos.append("rollback")

    def close(self):
        self.eventos.append("close")


class BancoFalso(Banco):
    dialeto = DialetoSqlServer()

    def __init__(self, conexao):
        self.conexao = conexao

    def _conectar(self):
        return self.conexao

    def trava_exclusiva(self, nome):
        return nullcontext(True)


OPERACOES = {
    SqlSessaoRepository: [
        ("buscar_usuario_ativo", MARCA),
        ("listar_grupos", MARCA),
        ("abrir_sessao", MARCA, MARCA, AGORA),
        ("buscar_ultimo_acesso", MARCA, MARCA),
        ("registrar_acesso", MARCA, MARCA, AGORA),
        ("encerrar_sessao", MARCA, MARCA),
    ],
    SqlRecuperacaoSenhaRepository: [
        ("buscar_usuario_ativo_por_cpf", MARCA),
        ("salvar_token", 1, MARCA, AGORA),
        ("consumir_tentativa", 1, 5),
        ("remover_token", 1),
        ("redefinir_senha", 1, MARCA, AGORA),
    ],
    SqlGestaoUsuarioRepository: [
        ("buscar_por_login", MARCA),
        ("buscar_por_id", 1),
        ("buscar_por_email", MARCA),
        ("atualizar_email", 1, MARCA, MARCA, MARCA, AGORA),
        ("atualizar_senha", 1, MARCA, AGORA),
        ("listar_grupos",),
        ("listar_usuarios_com_grupos",),
        ("listar_grupos_usuario", 1),
        ("substituir_grupos", 1, [MARCA, "RH"], MARCA, MARCA, AGORA),
        ("listar_usuarios_base",),
        ("inserir_usuario", PESSOA, MARCA, 2, AGORA),
        ("atualizar_cadastro", 1, PESSOA, MARCA, 1, AGORA),
        ("atualizar_cadastro", 1, PESSOA, MARCA, None, AGORA),
        ("adicionar_grupos", 1, [MARCA]),
        ("excluir_usuario", 1, MARCA),
    ],
    SqlChamadosRepository: [
        ("listar", None),
        ("listar", MARCA),
        ("buscar", 1),
        ("criar", CHAMADO, AGORA),
        ("atualizar", 1, {"status": MARCA, "prioridade": MARCA, "descricao": MARCA}, AGORA),
        ("buscar_evidencia", 1),
        ("excluir", 1),
    ],
    SqlAgendaRepository: [
        ("listar",),
        ("listar_carteiras",),
        ("buscar", 1),
        ("criar", VISITA, MARCA, AGORA),
        ("atualizar", 1, VISITA, MARCA, AGORA),
        ("excluir", 1, MARCA, AGORA),
        ("registrar_envio_ata", 1, MARCA, AGORA),
        ("listar_pendencias_abertas", MARCA),
        ("resolver_pendencia", 1, 1, MARCA, AGORA),
    ],
    SqlAuditoriaArquivosRepository: [("registrar", [EventoAuditoriaArquivo(*[MARCA] * 16, 1)], AGORA)],
    SqlPainelEmailsRepository: [
        ("listar_carteiras",),
        ("listar_valores", "GRUPO"),
        ("buscar_resumo", FILTRO),
        ("contar_por_dia", FILTRO),
        ("contar_por", "ID_TEMPLATE", FILTRO, 10),
        ("listar_detalhes", FILTRO),
    ],
    repositorio_areas: [
        ("listar",),
        ("buscar", 1),
        ("criar", {"tp_area": MARCA, "nm_area": MARCA}),
        ("atualizar", 1, {"nm_area": MARCA}),
        ("excluir", 1),
    ],
    repositorio_plataformas: [("criar", {"nm_plataforma": MARCA})],
    repositorio_tipos_solicitacao: [("criar", {"nm_tipo_solicitacao": MARCA})],
}


@pytest.mark.parametrize(
    ("fabrica", "operacao"),
    [
        pytest.param(fabrica, operacao, id=f"{fabrica.__name__}-{operacao[0]}")
        for fabrica, operacoes in OPERACOES.items()
        for operacao in operacoes
    ],
)
def test_comando_parametrizado_em_t_sql(fabrica, operacao):
    conexao = ConexaoFalsa()
    metodo, *argumentos = operacao

    getattr(fabrica(BancoFalso(conexao)), metodo)(*argumentos)

    assert conexao.comandos
    assert set(conexao.eventos) == {"commit", "close"}
    for sql, parametros in conexao.comandos:
        assert sql.count("?") == len(parametros)
        assert MARCA not in sql
        assert not re.search(r"\b(LIMIT|RETURNING|JULIANDAY|portal_TB|chamados_TB|agenda_TB|email_TB)\b", sql)
        assert re.search(r"\b(portal|chamados|agenda|email)\.TB_", sql)


@pytest.mark.parametrize("fabrica", [fabrica for fabrica in OPERACOES if isinstance(fabrica, type)])
def test_todos_os_metodos_com_sql_estao_na_lista(fabrica):
    publicos = {nome for nome in vars(fabrica) if not nome.startswith("_") and callable(getattr(fabrica, nome))}

    assert publicos - {operacao[0] for operacao in OPERACOES[fabrica]} <= {"trava_sincronizacao"}


def test_dialeto_sql_server():
    dialeto = DialetoSqlServer()

    assert dialeto.inserir("a.T", ["X", "Y"], "ID") == "INSERT INTO a.T (X, Y) OUTPUT INSERTED.ID VALUES (?, ?)"
    assert dialeto.limitar("SELECT A FROM a.T", 10) == "SELECT TOP (10) A FROM a.T"


def test_erro_desfaz_a_transacao_e_fecha_a_conexao():
    conexao = ConexaoFalsa(erro=RuntimeError("falha"))

    with pytest.raises(RuntimeError):
        BancoFalso(conexao).executar("UPDATE a.T SET X = ?", [1])

    assert conexao.eventos == ["rollback", "close"]


def test_string_de_conexao_protege_a_senha_e_exige_criptografia():
    config = ConfigSqlServer("srv", "banco", "robo", "a;b}c=d")

    texto = montar_string_conexao(config)

    assert "PWD={a;b}}c=d}" in texto
    assert "Encrypt=yes;TrustServerCertificate=no" in texto
    assert "a;b}c=d" not in repr(config)


def test_trava_entre_instancias_usa_sp_getapplock(monkeypatch):
    conexao = ConexaoFalsa()
    banco = BancoSqlServer(ConfigSqlServer("srv", "banco", "robo", "x"))
    monkeypatch.setattr(banco, "_conectar", lambda: conexao)

    with banco.trava_exclusiva("SYNC") as obtida:
        assert obtida

    abrir, liberar = conexao.comandos
    assert "sp_getapplock" in abrir[0] and abrir[1] == ("SYNC",)
    assert "sp_releaseapplock" in liberar[0]

    conexao.fetchone = lambda: (-1,)
    with banco.trava_exclusiva("SYNC") as obtida:
        assert not obtida
    assert "sp_getapplock" in conexao.comandos[-1][0]  # sem a trava, não há o que liberar


def test_esquemas_dos_dois_bancos_tem_as_mesmas_colunas():
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[1]
    sql_server = (raiz / "sql" / "001_criar_tabelas.sql").read_text(encoding="utf-8")
    sqlite = (raiz / "src/infrastructure/databases/esquema_sqlite.sql").read_text(encoding="utf-8")

    def colunas(texto, separador):
        tabelas = re.findall(rf"CREATE TABLE (\w+?){separador}(TB_\w+) \((.*?)\n\);", texto, re.DOTALL)
        return {
            (schema, tabela): re.findall(r"^    (?!CONSTRAINT|PRIMARY)(\w+)", corpo, re.MULTILINE)
            for schema, tabela, corpo in tabelas
        }

    assert colunas(sql_server, r"\.") == colunas(sqlite, "_")
    assert len(colunas(sqlite, "_")) == 16

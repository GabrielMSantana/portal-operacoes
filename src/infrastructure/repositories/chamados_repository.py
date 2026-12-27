from datetime import datetime

from src.infrastructure.databases.banco import Banco, Linha


class SqlCatalogoRepository:
    """CRUD de um catálogo. As colunas são fixas no código; só os valores vêm do usuário."""

    def __init__(self, banco: Banco, tabela: str, coluna_id: str, colunas: tuple[str, ...], ordem: str) -> None:
        self.banco = banco
        self.tabela = banco.dialeto.tabela("chamados", tabela)
        self.coluna_id = coluna_id
        self.colunas = colunas
        self.ordem = ordem
        self.selecao = ", ".join(f"{coluna.upper()} AS {coluna}" for coluna in (coluna_id, *colunas))

    def listar(self) -> list[Linha]:
        return self.banco.buscar_todos(f"SELECT {self.selecao} FROM {self.tabela} ORDER BY {self.ordem.upper()}")

    def buscar(self, item_id: int) -> Linha | None:
        return self.banco.buscar_um(
            f"SELECT {self.selecao} FROM {self.tabela} WHERE {self.coluna_id.upper()} = ?", [item_id]
        )

    def criar(self, valores: dict[str, str]) -> int:
        sql = self.banco.dialeto.inserir(
            self.tabela, [coluna.upper() for coluna in self.colunas], self.coluna_id.upper()
        )
        return self.banco.inserir(sql, [valores[coluna] for coluna in self.colunas])

    def atualizar(self, item_id: int, valores: dict[str, str]) -> bool:
        presentes = [coluna for coluna in self.colunas if coluna in valores]
        if not presentes:
            return False
        campos = ", ".join(f"{coluna.upper()} = ?" for coluna in presentes)
        return (
            self.banco.executar(
                f"UPDATE {self.tabela} SET {campos} WHERE {self.coluna_id.upper()} = ?",
                [*(valores[coluna] for coluna in presentes), item_id],
            )
            > 0
        )

    def excluir(self, item_id: int) -> bool:
        return self.banco.executar(f"DELETE FROM {self.tabela} WHERE {self.coluna_id.upper()} = ?", [item_id]) > 0


def repositorio_areas(banco: Banco) -> SqlCatalogoRepository:
    return SqlCatalogoRepository(banco, "TB_AREA", "id_area", ("tp_area", "nm_area"), "nm_area")


def repositorio_plataformas(banco: Banco) -> SqlCatalogoRepository:
    return SqlCatalogoRepository(banco, "TB_PLATAFORMA", "id_plataforma", ("nm_plataforma",), "nm_plataforma")


def repositorio_tipos_solicitacao(banco: Banco) -> SqlCatalogoRepository:
    return SqlCatalogoRepository(
        banco, "TB_TIPO_SOLICITACAO", "id_tipo_solicitacao", ("nm_tipo_solicitacao",), "nm_tipo_solicitacao"
    )


class SqlChamadosRepository:
    COLUNAS = """
        ID AS id,
        TITULO AS titulo,
        DESCRICAO AS descricao,
        STATUS AS status,
        PRIORIDADE AS prioridade,
        DT_ABERTURA AS criado_em,
        DT_ATUALIZACAO AS atualizado_em,
        SOLICITANTE_CPF AS cpf_solicitante,
        SOLICITANTE_NOME AS solicitante,
        SOLICITANTE_SETOR AS setor_solicitante,
        CASE WHEN EVIDENCIA IS NOT NULL THEN 1 ELSE 0 END AS possui_evidencia,
        EVIDENCIA_NOME AS evidencia_nome,
        EVIDENCIA_MIME AS evidencia_mime,
        EVIDENCIA_TAMANHO AS evidencia_tamanho
    """
    COLUNAS_NOVAS = (
        "TITULO",
        "DESCRICAO",
        "TIPO_SOLICITACAO",
        "PRIORIDADE",
        "SOLICITANTE_CPF",
        "SOLICITANTE_NOME",
        "SOLICITANTE_SETOR",
        "EVIDENCIA",
        "EVIDENCIA_MIME",
        "EVIDENCIA_NOME",
        "EVIDENCIA_TAMANHO",
        "STATUS",
        "DT_ABERTURA",
        "DT_ATUALIZACAO",
    )
    CAMPOS_EDITAVEIS = ("status", "prioridade", "descricao")

    def __init__(self, banco: Banco) -> None:
        self.banco = banco
        self.tabela = banco.dialeto.tabela("chamados", "TB_CHAMADO")

    def listar(self, cpf_solicitante: str | None) -> list[Linha]:
        # Compara com None de propósito: um CPF vazio lista zero chamados, e não todos.
        filtro, parametros = ("", []) if cpf_solicitante is None else ("WHERE SOLICITANTE_CPF = ?", [cpf_solicitante])
        return self.banco.buscar_todos(
            f"SELECT {self.COLUNAS} FROM {self.tabela} {filtro} ORDER BY DT_ABERTURA DESC, ID DESC", parametros
        )

    def buscar(self, chamado_id: int) -> Linha | None:
        return self.banco.buscar_um(f"SELECT {self.COLUNAS} FROM {self.tabela} WHERE ID = ?", [chamado_id])

    def criar(self, dados: Linha, agora: datetime) -> int:
        sql = self.banco.dialeto.inserir(self.tabela, self.COLUNAS_NOVAS, "ID")
        return self.banco.inserir(
            sql,
            [
                dados["titulo"],
                dados["descricao"],
                dados["tipo_solicitacao"],
                dados["prioridade"],
                dados["cpf_solicitante"],
                dados["solicitante"],
                dados["setor_solicitante"],
                dados.get("evidencia"),
                dados.get("evidencia_mime"),
                dados.get("evidencia_nome"),
                dados.get("evidencia_tamanho"),
                "open",
                agora,
                agora,
            ],
        )

    def atualizar(self, chamado_id: int, campos: dict[str, str], agora: datetime) -> bool:
        presentes = [campo for campo in self.CAMPOS_EDITAVEIS if campo in campos]
        if not presentes:
            return False
        atribuicoes = [f"{campo.upper()} = ?" for campo in presentes]
        parametros: list[object] = [campos[campo] for campo in presentes]
        if "status" in campos:
            atribuicoes.append("DT_FECHAMENTO = ?")
            parametros.append(agora if campos["status"] == "closed" else None)
        atribuicoes.append("DT_ATUALIZACAO = ?")
        parametros += [agora, chamado_id]
        return self.banco.executar(f"UPDATE {self.tabela} SET {', '.join(atribuicoes)} WHERE ID = ?", parametros) > 0

    def buscar_evidencia(self, chamado_id: int) -> Linha | None:
        return self.banco.buscar_um(
            f"""
            SELECT EVIDENCIA AS evidencia, EVIDENCIA_MIME AS evidencia_mime, EVIDENCIA_NOME AS evidencia_nome
            FROM {self.tabela}
            WHERE ID = ?
            """,
            [chamado_id],
        )

    def excluir(self, chamado_id: int) -> bool:
        return self.banco.executar(f"DELETE FROM {self.tabela} WHERE ID = ?", [chamado_id]) > 0

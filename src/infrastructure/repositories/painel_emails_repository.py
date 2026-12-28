from datetime import timedelta

from src.application.ports.emails import FiltroEnvios
from src.infrastructure.databases.banco import Banco, Linha


class SqlPainelEmailsRepository:
    """Só leitura sobre a fila do motor de disparo.

    A tabela recebe escrita o tempo todo, por isso o painel lê com NOLOCK no SQL Server:
    um número aproximado é aceitável aqui, travar o disparo não é.
    """

    COLUNAS_AGRUPAVEIS = {"NM_CARTEIRA", "GRUPO", "CANAL", "STATUS", "ID_TEMPLATE"}

    def __init__(self, banco: Banco) -> None:
        self.banco = banco
        self.dialeto = banco.dialeto
        self.origem = f"{banco.dialeto.tabela('email', 'TB_FILA_DISPARO')} {banco.dialeto.leitura_suja}".strip()

    def listar_carteiras(self) -> list[Linha]:
        return self.banco.buscar_todos(
            f"""
            SELECT ID_CEDENTE AS id_cedente, NM_CARTEIRA AS nm_carteira
            FROM {self.origem}
            WHERE NM_CARTEIRA IS NOT NULL AND NM_CARTEIRA <> ''
            GROUP BY ID_CEDENTE, NM_CARTEIRA
            ORDER BY NM_CARTEIRA
            """
        )

    def listar_valores(self, coluna: str) -> list[str]:
        self._conferir_coluna(coluna)
        linhas = self.banco.buscar_todos(
            f"""
            SELECT {coluna} AS valor
            FROM {self.origem}
            WHERE {coluna} IS NOT NULL AND {coluna} <> ''
            GROUP BY {coluna}
            ORDER BY {coluna}
            """
        )
        return [str(linha["valor"]) for linha in linhas]

    def buscar_resumo(self, filtro: FiltroEnvios) -> Linha:
        where, parametros = self._filtrar(filtro)
        linha = self.banco.buscar_um(
            f"""
            SELECT
                COUNT(*) AS total_envios,
                SUM(CASE WHEN STATUS = 'SUCESSO' THEN 1 ELSE 0 END) AS total_sucesso,
                AVG({self.dialeto.segundos_entre("DT_INCLUSAO", "DT_ENVIO")}) AS tempo_medio_envio
            FROM {self.origem}
            {where}
            """,
            parametros,
        )
        return linha or {}

    def contar_por_dia(self, filtro: FiltroEnvios) -> list[Linha]:
        where, parametros = self._filtrar(filtro)
        dia = self.dialeto.dia("DT_ENVIO")
        return self.banco.buscar_todos(
            f"SELECT {dia} AS dia, COUNT(*) AS total FROM {self.origem} {where} GROUP BY {dia} ORDER BY dia", parametros
        )

    def contar_por(self, coluna: str, filtro: FiltroEnvios, limite: int | None = None) -> list[Linha]:
        self._conferir_coluna(coluna)
        where, parametros = self._filtrar(filtro)
        sql = (
            f"SELECT {coluna} AS valor, COUNT(*) AS total FROM {self.origem} {where} "
            f"GROUP BY {coluna} ORDER BY total DESC, valor"
        )
        return self.banco.buscar_todos(self.dialeto.limitar(sql, limite) if limite else sql, parametros)

    def listar_detalhes(self, filtro: FiltroEnvios) -> list[Linha]:
        where, parametros = self._filtrar(filtro)
        return self.banco.buscar_todos(
            f"""
            SELECT
                ID AS id,
                ID_CLIENTE AS id_cliente,
                ID_CEDENTE AS id_cedente,
                NM_CARTEIRA AS nm_carteira,
                GRUPO AS grupo,
                CANAL AS canal,
                EMAIL_CLIENTE AS email_cliente,
                EMAIL_EMPRESA AS email_empresa,
                ID_TEMPLATE AS id_template,
                VARIAVEIS_JSON AS variaveis_json,
                STATUS AS status,
                DT_INCLUSAO AS dt_inclusao,
                DT_ENVIO AS dt_envio
            FROM {self.origem}
            {where}
            ORDER BY DT_ENVIO DESC, ID DESC
            """,
            parametros,
        )

    def _filtrar(self, filtro: FiltroEnvios) -> tuple[str, list[object]]:
        condicoes = ["DT_ENVIO >= ?", "DT_ENVIO < ?"]
        parametros: list[object] = [filtro.inicio, filtro.fim + timedelta(days=1)]
        for coluna, valor in (
            ("ID_CEDENTE", filtro.id_cedente),
            ("GRUPO", filtro.grupo),
            ("CANAL", filtro.canal),
            ("STATUS", filtro.status),
        ):
            if valor is not None:
                condicoes.append(f"{coluna} = ?")
                parametros.append(valor)
        return "WHERE " + " AND ".join(condicoes), parametros

    def _conferir_coluna(self, coluna: str) -> None:
        if coluna not in self.COLUNAS_AGRUPAVEIS:
            raise ValueError(f"Coluna não permitida no painel: {coluna}")

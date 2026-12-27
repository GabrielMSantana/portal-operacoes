from datetime import datetime

from src.infrastructure.databases.banco import Banco, Linha, Transacao

TAMANHO_LOTE = 1000  # o SQL Server aceita no máximo 2.100 parâmetros por comando


class SqlAgendaRepository:
    COLUNAS_DADOS = (
        "dia",
        "horario_entrada",
        "horario_saida",
        "carteira",
        "local_visita",
        "motivo_visita",
        "status_visita",
        "resumo_visita",
        "o_que_foi_feito",
        "observacoes",
    )

    def __init__(self, banco: Banco) -> None:
        self.banco = banco
        self.visitas = banco.dialeto.tabela("agenda", "TB_VISITA")
        self.pendencias = banco.dialeto.tabela("agenda", "TB_VISITA_PENDENCIA")
        self.participantes = banco.dialeto.tabela("agenda", "TB_VISITA_PARTICIPANTE")
        self.carteiras = banco.dialeto.tabela("agenda", "TB_CARTEIRA_VISITA")
        self.usuarios = banco.dialeto.tabela("portal", "TB_USUARIO")

    def listar(self) -> list[Linha]:
        with self.banco.transacao() as transacao:
            visitas = transacao.buscar_todos(
                f"{self._select_visitas()} WHERE V.FL_ATIVO = 1 ORDER BY V.DIA DESC, V.HORARIO_ENTRADA DESC, V.ID_VISITA DESC"
            )
            self._anexar_filhos(transacao, visitas)
            return visitas

    def listar_carteiras(self) -> list[Linha]:
        return self.banco.buscar_todos(
            f"SELECT ID_CEDENTE AS id_cedente, CARTEIRA AS nome_cedente FROM {self.carteiras} ORDER BY CARTEIRA"
        )

    def buscar(self, visita_id: int) -> Linha | None:
        with self.banco.transacao() as transacao:
            visita = transacao.buscar_um(f"{self._select_visitas()} WHERE V.ID_VISITA = ? AND V.FL_ATIVO = 1", [visita_id])
            if visita:
                self._anexar_filhos(transacao, [visita])
            return visita

    def criar(self, dados: Linha, login: str | None, agora: datetime) -> int:
        colunas = [*(coluna.upper() for coluna in self.COLUNAS_DADOS), "NM_LOGIN_CRIACAO", "DT_CRIACAO", "FL_ATIVO"]
        with self.banco.transacao() as transacao:
            visita_id = transacao.inserir(
                self.banco.dialeto.inserir(self.visitas, colunas, "ID_VISITA"),
                [*(dados[coluna] for coluna in self.COLUNAS_DADOS), login, agora, 1],
            )
            self._inserir_pendencias(transacao, visita_id, dados["pendencias"], agora)
            self._inserir_participantes(transacao, visita_id, dados["participantes"])
            return visita_id

    def atualizar(self, visita_id: int, dados: Linha, login: str | None, agora: datetime) -> bool:
        campos = ", ".join(f"{coluna.upper()} = ?" for coluna in self.COLUNAS_DADOS)
        with self.banco.transacao() as transacao:
            alteradas = transacao.executar(
                f"""
                UPDATE {self.visitas}
                SET {campos}, NM_LOGIN_ATUALIZACAO = ?, DT_ATUALIZACAO = ?
                WHERE ID_VISITA = ? AND FL_ATIVO = 1
                """,
                [*(dados[coluna] for coluna in self.COLUNAS_DADOS), login, agora, visita_id],
            )
            if not alteradas:
                return False
            self._sincronizar_pendencias(transacao, visita_id, dados["pendencias"], agora)
            self._desativar_filhos(transacao, self.participantes, visita_id, agora)
            self._inserir_participantes(transacao, visita_id, dados["participantes"])
            return True

    def excluir(self, visita_id: int, login: str | None, agora: datetime) -> bool:
        with self.banco.transacao() as transacao:
            excluidas = transacao.executar(
                f"""
                UPDATE {self.visitas}
                SET FL_ATIVO = 0, STATUS_VISITA = 'APAGADA', NM_LOGIN_EXCLUSAO = ?, DT_EXCLUSAO = ?, DT_ATUALIZACAO = ?
                WHERE ID_VISITA = ? AND FL_ATIVO = 1
                """,
                [login, agora, agora, visita_id],
            )
            if not excluidas:
                return False
            self._desativar_filhos(transacao, self.pendencias, visita_id, agora)
            self._desativar_filhos(transacao, self.participantes, visita_id, agora)
            return True

    def registrar_envio_ata(self, visita_id: int, login: str | None, agora: datetime) -> bool:
        return (
            self.banco.executar(
                f"""
                UPDATE {self.visitas} SET NM_LOGIN_ENVIO_ATA = ?, DT_ENVIO_ATA = ?
                WHERE ID_VISITA = ? AND FL_ATIVO = 1
                """,
                [login, agora, visita_id],
            )
            > 0
        )

    def listar_pendencias_abertas(self, login: str) -> list[Linha]:
        return self.banco.buscar_todos(
            f"""
            SELECT
                P.ID_PENDENCIA AS id,
                P.ID_VISITA AS agenda_id,
                V.DIA AS date,
                V.HORARIO_ENTRADA AS horario_entrada,
                V.HORARIO_SAIDA AS horario_saida,
                V.CARTEIRA AS carteira,
                V.MOTIVO_VISITA AS motivo_visita,
                P.DESCRICAO AS descricao,
                P.RESPONSAVEL AS responsavel,
                P.OBSERVACAO AS observacao,
                P.STATUS_PENDENCIA AS status_pendencia,
                P.DT_CRIACAO AS created_at
            FROM {self.pendencias} AS P
            INNER JOIN {self.visitas} AS V ON V.ID_VISITA = P.ID_VISITA
            WHERE P.FL_ATIVO = 1
              AND V.FL_ATIVO = 1
              AND P.STATUS_PENDENCIA = 'PENDENTE'
              AND V.NM_LOGIN_CRIACAO = ?
            ORDER BY V.DIA ASC, V.HORARIO_ENTRADA ASC, P.ID_PENDENCIA ASC
            """,
            [login],
        )

    def resolver_pendencia(self, visita_id: int, pendencia_id: int, login: str | None, agora: datetime) -> bool:
        return (
            self.banco.executar(
                f"""
                UPDATE {self.pendencias}
                SET STATUS_PENDENCIA = 'RESOLVIDA', NM_LOGIN_RESOLUCAO = ?, DT_RESOLUCAO = ?, DT_ATUALIZACAO = ?
                WHERE ID_PENDENCIA = ?
                  AND ID_VISITA = ?
                  AND FL_ATIVO = 1
                  AND STATUS_PENDENCIA = 'PENDENTE'
                  AND EXISTS (SELECT 1 FROM {self.visitas} WHERE ID_VISITA = ? AND FL_ATIVO = 1)
                """,
                [login, agora, agora, pendencia_id, visita_id, visita_id],
            )
            > 0
        )

    def _select_visitas(self) -> str:
        return f"""
            SELECT
                V.ID_VISITA AS id,
                V.DIA AS date,
                V.HORARIO_ENTRADA AS horario_entrada,
                V.HORARIO_SAIDA AS horario_saida,
                V.CARTEIRA AS carteira,
                V.LOCAL_VISITA AS local_visita,
                V.MOTIVO_VISITA AS motivo_visita,
                V.STATUS_VISITA AS status_visita,
                V.RESUMO_VISITA AS resumo_visita,
                V.O_QUE_FOI_FEITO AS o_que_foi_feito,
                V.OBSERVACOES AS observacoes,
                V.NM_LOGIN_CRIACAO AS login_criacao,
                U.NM_COLABORADOR AS nome_criacao,
                V.NM_LOGIN_ATUALIZACAO AS login_atualizacao,
                V.NM_LOGIN_EXCLUSAO AS login_exclusao,
                V.NM_LOGIN_ENVIO_ATA AS login_envio_ata,
                V.DT_CRIACAO AS created_at,
                V.DT_ATUALIZACAO AS updated_at,
                V.DT_ENVIO_ATA AS data_envio_ata
            FROM {self.visitas} AS V
            LEFT JOIN {self.usuarios} AS U ON U.NM_LOGIN = V.NM_LOGIN_CRIACAO
        """

    def _anexar_filhos(self, transacao: Transacao, visitas: list[Linha]) -> None:
        por_id = {int(visita["id"]): visita for visita in visitas}
        for visita in visitas:
            visita["pendencias"] = []
            visita["participantes"] = []
        ids = list(por_id)
        for inicio in range(0, len(ids), TAMANHO_LOTE):
            lote = ids[inicio : inicio + TAMANHO_LOTE]
            marcadores = ", ".join("?" for _ in lote)
            for pendencia in transacao.buscar_todos(
                f"""
                SELECT
                    ID_PENDENCIA AS id,
                    ID_VISITA AS visita_id,
                    DESCRICAO AS descricao,
                    RESPONSAVEL AS responsavel,
                    OBSERVACAO AS observacao,
                    STATUS_PENDENCIA AS status_pendencia,
                    NM_LOGIN_RESOLUCAO AS login_resolucao,
                    DT_RESOLUCAO AS data_resolucao
                FROM {self.pendencias}
                WHERE FL_ATIVO = 1 AND ID_VISITA IN ({marcadores})
                ORDER BY ID_PENDENCIA
                """,
                lote,
            ):
                por_id[int(pendencia["visita_id"])]["pendencias"].append(pendencia)
            for participante in transacao.buscar_todos(
                f"""
                SELECT
                    ID_PARTICIPANTE AS id,
                    ID_VISITA AS visita_id,
                    TIPO_PARTICIPANTE AS tipo,
                    NOME AS nome,
                    AREA_CARGO AS area_cargo,
                    OBSERVACAO AS observacao
                FROM {self.participantes}
                WHERE FL_ATIVO = 1 AND ID_VISITA IN ({marcadores})
                ORDER BY TIPO_PARTICIPANTE, ID_PARTICIPANTE
                """,
                lote,
            ):
                por_id[int(participante["visita_id"])]["participantes"].append(participante)

    def _sincronizar_pendencias(
        self, transacao: Transacao, visita_id: int, pendencias: list[Linha], agora: datetime
    ) -> None:
        """Atualiza as que continuam, insere as novas e desativa as que sumiram. O status só muda ao resolver."""
        existentes = {
            int(linha["id"])
            for linha in transacao.buscar_todos(
                f"SELECT ID_PENDENCIA AS id FROM {self.pendencias} WHERE ID_VISITA = ? AND FL_ATIVO = 1", [visita_id]
            )
        }
        mantidas: set[int] = set()
        novas: list[Linha] = []
        for pendencia in pendencias:
            pendencia_id = int(pendencia.get("id") or 0)
            if pendencia_id not in existentes:
                novas.append(pendencia)
                continue
            mantidas.add(pendencia_id)
            transacao.executar(
                f"""
                UPDATE {self.pendencias}
                SET DESCRICAO = ?, RESPONSAVEL = ?, OBSERVACAO = ?, DT_ATUALIZACAO = ?
                WHERE ID_VISITA = ? AND ID_PENDENCIA = ? AND FL_ATIVO = 1
                """,
                [
                    pendencia["descricao"],
                    pendencia["responsavel"],
                    pendencia["observacao"],
                    agora,
                    visita_id,
                    pendencia_id,
                ],
            )
        self._inserir_pendencias(transacao, visita_id, novas, agora)
        for pendencia_id in sorted(existentes - mantidas):
            transacao.executar(
                f"UPDATE {self.pendencias} SET FL_ATIVO = 0, DT_ATUALIZACAO = ? WHERE ID_PENDENCIA = ? AND ID_VISITA = ?",
                [agora, pendencia_id, visita_id],
            )

    def _inserir_pendencias(self, transacao: Transacao, visita_id: int, pendencias: list[Linha], agora: datetime) -> None:
        for pendencia in pendencias:
            transacao.executar(
                f"""
                INSERT INTO {self.pendencias}
                    (ID_VISITA, DESCRICAO, RESPONSAVEL, OBSERVACAO, STATUS_PENDENCIA, DT_CRIACAO, FL_ATIVO)
                VALUES (?, ?, ?, ?, ?, ?, 1)
                """,
                [
                    visita_id,
                    pendencia["descricao"],
                    pendencia["responsavel"],
                    pendencia["observacao"],
                    pendencia["status_pendencia"],
                    agora,
                ],
            )

    def _inserir_participantes(self, transacao: Transacao, visita_id: int, participantes: list[Linha]) -> None:
        for participante in participantes:
            transacao.executar(
                f"""
                INSERT INTO {self.participantes} (ID_VISITA, TIPO_PARTICIPANTE, NOME, AREA_CARGO, OBSERVACAO, FL_ATIVO)
                VALUES (?, ?, ?, ?, ?, 1)
                """,
                [
                    visita_id,
                    participante["tipo"],
                    participante["nome"],
                    participante["area_cargo"],
                    participante["observacao"],
                ],
            )

    def _desativar_filhos(self, transacao: Transacao, tabela: str, visita_id: int, agora: datetime) -> None:
        transacao.executar(
            f"UPDATE {tabela} SET FL_ATIVO = 0, DT_ATUALIZACAO = ? WHERE ID_VISITA = ? AND FL_ATIVO = 1",
            [agora, visita_id],
        )

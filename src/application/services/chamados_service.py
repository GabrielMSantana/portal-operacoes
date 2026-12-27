from collections import Counter
from typing import Any

from src.application.ports.chamados import ChamadosRepository
from src.domain.atendimento import aguardando_solicitante, contem_bloco_de_controle, resposta_preserva_atendimento
from src.domain.cpf import normalizar_cpf
from src.domain.entities.arquivo_recebido import ArquivoRecebido
from src.domain.entities.usuario import AuthenticatedUser
from src.domain.evidencia import montar_evidencia
from src.shared.exception import NaoEncontradoException, PortalException
from src.shared.tempo import Relogio, texto_data_hora


class ChamadosService:
    MANAGER_GROUPS = {"ADMINISTRADORES DE SISTEMA", "DESENVOLVIMENTO"}
    STATUS_VALIDOS = {"open", "in_progress", "closed"}
    PRIORIDADES_VALIDAS = {"low", "medium", "high", "urgent"}
    TIPOS_SOLICITACAO_VALIDOS = {"transferencia_arquivo", "carga", "outro"}

    def __init__(self, repository: ChamadosRepository, relogio: Relogio) -> None:
        self.repository = repository
        self.relogio = relogio

    def listar_chamados(self, current_user: AuthenticatedUser) -> dict[str, Any]:
        modo_gestao = self._can_manage(current_user)
        linhas = self.repository.listar(None if modo_gestao else current_user.nu_cpf_colaborador)
        itens = [self._map_chamado(linha) for linha in linhas]
        resumo = Counter(item["status"] for item in itens)
        return {
            "itens": itens,
            "resumo": {
                "total": len(itens),
                "abertos": resumo["open"],
                "em_andamento": resumo["in_progress"],
                "fechados": resumo["closed"],
            },
            "modo_gestao": modo_gestao,
        }

    def criar_chamado(
        self,
        current_user: AuthenticatedUser,
        titulo: str,
        descricao: str,
        tipo_solicitacao: str,
        prioridade: str,
        evidencias: list[ArquivoRecebido],
    ) -> dict[str, Any]:
        titulo = titulo.strip()
        descricao = descricao.strip()
        tipo_solicitacao = tipo_solicitacao.strip().lower()
        if not titulo or not descricao:
            raise PortalException("Título e descrição são obrigatórios.")
        if len(titulo) > 255:
            raise PortalException("O título deve ter no máximo 255 caracteres.")
        if tipo_solicitacao not in self.TIPOS_SOLICITACAO_VALIDOS:
            raise PortalException("Tipo de solicitação inválido.")
        if not self._can_manage(current_user) and contem_bloco_de_controle(descricao):
            raise PortalException("A descrição contém marcadores reservados ao atendimento.")

        chamado_id = self.repository.criar(
            {
                "titulo": titulo,
                "descricao": descricao,
                "tipo_solicitacao": tipo_solicitacao,
                "prioridade": self._validar_prioridade(prioridade),
                "cpf_solicitante": current_user.nu_cpf_colaborador,
                "solicitante": current_user.nm_colaborador,
                "setor_solicitante": current_user.centro_custo or current_user.nm_funcao or "Não informado",
                **montar_evidencia(evidencias),
            },
            self.relogio(),
        )
        return self._map_chamado(self._buscar(chamado_id))

    def atualizar_chamado(
        self, chamado_id: int, current_user: AuthenticatedUser, payload: dict[str, Any]
    ) -> dict[str, Any]:
        chamado = self._buscar_com_acesso(chamado_id, current_user)
        campos = {campo: str(valor) for campo, valor in payload.items() if valor is not None}
        if "descricao" in campos:
            campos["descricao"] = campos["descricao"].strip()
            if not campos["descricao"]:
                raise PortalException("A descrição não pode ficar vazia.")
        if not self._can_manage(current_user):
            self._ensure_requester_update_allowed(chamado, campos)
        if "status" in campos:
            campos["status"] = self._validar_status(campos["status"])
        if "prioridade" in campos:
            campos["prioridade"] = self._validar_prioridade(campos["prioridade"])
        if not self.repository.atualizar(chamado_id, campos, self.relogio()):
            raise PortalException("Nenhum campo válido foi enviado para atualização.")
        return self._map_chamado(self._buscar(chamado_id))

    def buscar_evidencia(self, chamado_id: int, current_user: AuthenticatedUser) -> tuple[str, bytes]:
        self._buscar_com_acesso(chamado_id, current_user)
        evidencia = self.repository.buscar_evidencia(chamado_id)
        if not evidencia or not evidencia["evidencia"]:
            raise NaoEncontradoException("Evidência não encontrada.")
        return str(evidencia["evidencia_nome"] or "evidencia"), bytes(evidencia["evidencia"])

    def excluir_chamado(self, chamado_id: int, current_user: AuthenticatedUser) -> None:
        chamado = self._buscar_com_acesso(chamado_id, current_user)
        if self._can_manage(current_user):
            raise PortalException("Somente o solicitante pode excluir o chamado.", status_code=403)
        if chamado["status"] != "open":
            raise PortalException("Somente chamados em aberto podem ser excluídos pelo solicitante.", status_code=403)
        self.repository.excluir(chamado_id)

    def _buscar(self, chamado_id: int) -> dict[str, Any]:
        chamado = self.repository.buscar(chamado_id)
        if not chamado:
            raise NaoEncontradoException("Chamado não encontrado.")
        return chamado

    def _buscar_com_acesso(self, chamado_id: int, current_user: AuthenticatedUser) -> dict[str, Any]:
        chamado = self._buscar(chamado_id)
        cpf_usuario = normalizar_cpf(current_user.nu_cpf_colaborador)
        dono = bool(cpf_usuario) and cpf_usuario == normalizar_cpf(chamado["cpf_solicitante"])
        if not dono and not self._can_manage(current_user):
            raise PortalException("Você não possui acesso a este chamado.", status_code=403)
        return chamado

    def _can_manage(self, current_user: AuthenticatedUser) -> bool:
        return any(grupo in self.MANAGER_GROUPS for grupo in current_user.grupos)

    def _ensure_requester_update_allowed(self, chamado: dict[str, Any], campos: dict[str, str]) -> None:
        if "status" in campos or "prioridade" in campos:
            raise PortalException(
                "Somente o time de desenvolvimento pode atualizar status ou prioridade do chamado.", status_code=403
            )
        if "descricao" not in campos:
            raise PortalException("Nenhum campo válido foi enviado para atualização.")
        descricao_atual = str(chamado["descricao"])
        if chamado["status"] == "open" and not contem_bloco_de_controle(descricao_atual):
            # Antes do atendimento começar, o solicitante corrige o próprio pedido.
            if contem_bloco_de_controle(campos["descricao"]):
                raise PortalException("A descrição usa um marcador reservado ao atendimento.", status_code=403)
            return
        if not aguardando_solicitante(descricao_atual):
            raise PortalException("Este chamado não está aguardando informações do solicitante.", status_code=403)
        if not resposta_preserva_atendimento(descricao_atual, campos["descricao"]):
            raise PortalException("A resposta não pode alterar o que o atendimento registrou.", status_code=403)

    def _validar_status(self, valor: str) -> str:
        status = valor.strip().lower()
        if status not in self.STATUS_VALIDOS:
            raise PortalException("Status inválido.")
        return status

    def _validar_prioridade(self, valor: str) -> str:
        prioridade = valor.strip().lower()
        if prioridade not in self.PRIORIDADES_VALIDAS:
            raise PortalException("Prioridade inválida.")
        return prioridade

    def _map_chamado(self, item: dict[str, Any]) -> dict[str, Any]:
        return {
            **item,
            "criado_em": texto_data_hora(item["criado_em"]),
            "atualizado_em": texto_data_hora(item["atualizado_em"]),
            "possui_evidencia": bool(item["possui_evidencia"]),
            "evidencia_nome": item["evidencia_nome"] or "",
            "evidencia_mime": item["evidencia_mime"] or "",
            "evidencia_tamanho": int(item["evidencia_tamanho"] or 0),
        }

import logging
from datetime import timedelta
from typing import Any

from src.application.ports.usuarios import DiretorioUsuarios, ProtetorSenha, SincronizacaoRepository
from src.domain.cpf import normalizar_cpf
from src.domain.entities.colaborador_ativo import ColaboradorAtivo
from src.domain.grupos_automaticos import determinar_grupos, funcao_sem_acesso
from src.domain.senha import gerar_senha_aleatoria
from src.domain.status_usuario import (
    STATUS_USUARIO_ATIVO,
    STATUS_USUARIO_DESATIVADO,
    STATUS_USUARIO_MANUAL,
    STATUS_USUARIO_OVERRIDE_GRUPO,
    STATUS_USUARIO_PRIMEIRO_ACESSO,
)
from src.shared.exception import IntegracaoException
from src.shared.tempo import Relogio, para_datetime

logger = logging.getLogger("portal.usuarios-sync")

JANELA_OVERRIDE_GRUPOS = timedelta(days=2)


class SincronizacaoUsuariosService:
    """Mantém os usuários do portal iguais aos colaboradores ativos do diretório.

    Quem entra ganha conta e grupo automático, quem muda de área tem o cadastro atualizado
    e quem sai perde o acesso. O diretório é só lido; nada é gravado nele.
    """

    def __init__(
        self,
        repository: SincronizacaoRepository,
        diretorio: DiretorioUsuarios,
        senhas: ProtetorSenha,
        relogio: Relogio,
    ) -> None:
        self.repository = repository
        self.diretorio = diretorio
        self.senhas = senhas
        self.relogio = relogio

    def sincronizar(self) -> dict[str, int]:
        with self.repository.trava_sincronizacao() as obtida:
            if not obtida:
                logger.info("Sincronização ignorada: outra instância já está em execução.")
                return self._resumo_vazio()
            resumo = self._sincronizar()
            logger.info("Sincronização de usuários concluída: %s", resumo)
            return resumo

    def _sincronizar(self) -> dict[str, int]:
        encontrados = self.diretorio.listar_colaboradores_ativos()
        if not encontrados:
            # Diretório fora do ar ou base errada: seguir em frente apagaria todos os usuários.
            raise IntegracaoException("O diretório não devolveu nenhum colaborador. Sincronização cancelada.")

        colaboradores = [
            colaborador
            for colaborador in encontrados
            if normalizar_cpf(colaborador.cpf) and not funcao_sem_acesso(colaborador.nm_funcao, colaborador.desc_funcao)
        ]
        usuarios = self.repository.listar_usuarios_base()
        por_cpf = {usuario["nu_cpf_colaborador"]: usuario for usuario in usuarios}
        por_login = {usuario["nm_login"]: usuario for usuario in usuarios}
        grupos_validos = {linha["nm_grupo"] for linha in self.repository.listar_grupos()}
        resumo = {**self._resumo_vazio(), "colaboradores_lidos": len(colaboradores)}
        mantidos: set[int] = set()

        for colaborador in colaboradores:
            if not colaborador.login:
                resumo["usuarios_sem_login"] += 1
                continue
            usuario = por_cpf.get(colaborador.cpf) or por_login.get(colaborador.login)
            if usuario:
                mantidos.add(usuario["id"])
                if int(usuario["status"]) in {STATUS_USUARIO_MANUAL, STATUS_USUARIO_DESATIVADO}:
                    continue
                ajuste_manual = self._override_grupos_ativo(usuario)
                self._atualizar(usuario, colaborador, ajuste_manual)
                resumo["usuarios_atualizados"] += 1
                if ajuste_manual:
                    continue
                id_usuario = usuario["id"]
            else:
                id_criado = self._criar(colaborador)
                if id_criado is None:
                    continue
                id_usuario = id_criado
                resumo["usuarios_criados"] += 1
            resumo["grupos_atualizados"] += self._completar_grupos(id_usuario, colaborador, grupos_validos)

        for usuario in usuarios:
            if usuario["id"] in mantidos or int(usuario["status"]) == STATUS_USUARIO_MANUAL:
                continue
            self.repository.excluir_usuario(usuario["id"], usuario["nm_login"])
            resumo["usuarios_removidos"] += 1
        return resumo

    def _atualizar(self, usuario: dict[str, Any], colaborador: ColaboradorAtivo, ajuste_manual: bool) -> None:
        # O e-mail do cadastro tem prioridade: a pessoa pode ter trocado o dela no portal.
        email = str(usuario["email"] or "").strip() or colaborador.email
        primeiro_acesso = int(usuario["status"]) == STATUS_USUARIO_PRIMEIRO_ACESSO
        status = None if ajuste_manual or primeiro_acesso else STATUS_USUARIO_ATIVO
        self.repository.atualizar_cadastro(usuario["id"], colaborador, email, status, self.relogio())

    def _criar(self, colaborador: ColaboradorAtivo) -> int | None:
        senha_hash = self.senhas.gerar_hash(gerar_senha_aleatoria())
        id_usuario = self.repository.inserir_usuario(
            colaborador, senha_hash, STATUS_USUARIO_PRIMEIRO_ACESSO, self.relogio()
        )
        if id_usuario is None:
            logger.warning("Usuário não criado: login ou CPF já em uso. login=%s", colaborador.login)
        return id_usuario

    def _completar_grupos(self, id_usuario: int, colaborador: ColaboradorAtivo, grupos_validos: set[str]) -> int:
        """Só completa quem está sem grupo: o que um administrador ajustou à mão prevalece."""
        if self.repository.listar_grupos_usuario(id_usuario):
            return 0
        grupos = sorted(determinar_grupos(colaborador, grupos_validos))
        if not grupos:
            return 0
        self.repository.adicionar_grupos(id_usuario, grupos)
        return 1

    def _override_grupos_ativo(self, usuario: dict[str, Any]) -> bool:
        if int(usuario["status"]) != STATUS_USUARIO_OVERRIDE_GRUPO:
            return False
        ajustado_em = para_datetime(usuario["dt_atualizacao"])
        return ajustado_em is not None and self.relogio() < ajustado_em + JANELA_OVERRIDE_GRUPOS

    def _resumo_vazio(self) -> dict[str, int]:
        return {
            "colaboradores_lidos": 0,
            "usuarios_criados": 0,
            "usuarios_atualizados": 0,
            "usuarios_removidos": 0,
            "grupos_atualizados": 0,
            "usuarios_sem_login": 0,
        }

import hmac
import logging
import secrets
from datetime import timedelta
from html import escape

from src.application.ports.mensageria import EnviadorEmail
from src.application.ports.usuarios import (
    EmissorToken,
    LimitadorTentativas,
    ProtetorSenha,
    RecuperacaoSenhaRepository,
)
from src.domain.cpf import normalizar_cpf
from src.domain.senha import validar_nova_senha
from src.shared.exception import PortalException
from src.shared.tempo import Relogio, para_datetime

logger = logging.getLogger("portal.recuperacao-senha")

VALIDADE_TOKEN = timedelta(minutes=15)
TENTATIVAS_POR_TOKEN = 5


class RecuperacaoSenhaService:
    """Recuperação por token enviado ao e-mail do cadastro.

    Nenhuma resposta diz se o CPF existe: a API é pública e o CPF, sozinho,
    não pode servir para descobrir o login ou o e-mail de alguém.
    """

    def __init__(
        self,
        repository: RecuperacaoSenhaRepository,
        email_service: EnviadorEmail,
        token_service: EmissorToken,
        senhas: ProtetorSenha,
        limitador: LimitadorTentativas,
        relogio: Relogio,
    ) -> None:
        self.repository = repository
        self.email_service = email_service
        self.token_service = token_service
        self.senhas = senhas
        self.limitador = limitador
        self.relogio = relogio

    def registrar_pedido(self, cpf_informado: str, host: str) -> None:
        """Limita os pedidos por CPF e por origem, para ninguém lotar a caixa de outra pessoa."""
        for chave in (f"cpf|{normalizar_cpf(cpf_informado)}", f"host|{host}"):
            self.limitador.verificar(chave)
            self.limitador.registrar(chave)

    def enviar_token(self, cpf_informado: str) -> None:
        """Roda depois da resposta: nem o conteúdo nem a demora revelam se o CPF existe."""
        usuario = self.repository.buscar_usuario_ativo_por_cpf(normalizar_cpf(cpf_informado))
        email = str((usuario or {}).get("email") or "").strip().lower()
        if not usuario or not email:
            logger.info("Pedido de recuperação ignorado: CPF sem cadastro ativo ou sem e-mail.")
            return

        token = "".join(secrets.choice("0123456789") for _ in range(6))
        self.repository.salvar_token(usuario["id"], self._assinar(usuario["id"], token), self.relogio() + VALIDADE_TOKEN)
        try:
            self.email_service.enviar_html(
                [email], "Recuperação de senha - Portal de Operações", self._montar_email(usuario["nm_colaborador"], token)
            )
        except PortalException:
            logger.exception("Falha ao enviar o token de recuperação. id_usuario=%s", usuario["id"])

    def redefinir_senha_com_token(self, cpf_informado: str, token: str, nova_senha: str, confirmacao: str) -> str:
        validar_nova_senha(nova_senha, confirmacao)
        invalido = PortalException("Token de recuperação inválido ou expirado.")

        usuario = self.repository.buscar_usuario_ativo_por_cpf(normalizar_cpf(cpf_informado))
        registro = self.repository.consumir_tentativa(usuario["id"], TENTATIVAS_POR_TOKEN) if usuario else None
        if not usuario or not registro:
            raise invalido
        expira_em = para_datetime(registro["expira_em"])
        if expira_em is None or self.relogio() > expira_em:
            self.repository.remover_token(usuario["id"])
            raise invalido
        if not hmac.compare_digest(registro["hash_token"], self._assinar(usuario["id"], token.strip())):
            raise invalido

        self.repository.redefinir_senha(usuario["id"], self.senhas.gerar_hash(nova_senha), self.relogio())
        return "Senha atualizada com sucesso. Entre com a nova senha."

    def _assinar(self, id_usuario: int, token: str) -> str:
        return self.token_service.assinar(f"{id_usuario}:{token}")

    def _montar_email(self, nome: str, token: str) -> str:
        return f"""
        <html>
          <body style="font-family: Arial, sans-serif; color: #111827;">
            <h2>Recuperação de senha</h2>
            <p>Olá, {escape(nome.title())}.</p>
            <p>Use o token abaixo para redefinir sua senha no Portal de Operações:</p>
            <p style="font-size: 28px; font-weight: bold; letter-spacing: 4px;">{token}</p>
            <p>Esse token expira em 15 minutos. Se você não pediu, ignore este e-mail.</p>
          </body>
        </html>
        """

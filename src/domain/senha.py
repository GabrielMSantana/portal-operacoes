import secrets
import string

from src.shared.exception import PortalException

ESPECIAIS = "@$!%*?&#"


def validar_nova_senha(nova_senha: str, confirmacao: str) -> None:
    if nova_senha != confirmacao:
        raise PortalException("As senhas digitadas precisam ser iguais.")
    digitos = sum(char.isdigit() for char in nova_senha)
    especiais = sum(not char.isalnum() for char in nova_senha)
    if len(nova_senha) < 7 or digitos < 2 or especiais < 1:
        raise PortalException(
            "A senha digitada não cumpre os requisitos mínimos: 7 caracteres, 2 números e 1 caractere especial."
        )


def gerar_senha_aleatoria(tamanho: int = 24) -> str:
    """Senha de contas criadas pela sincronização. Ninguém a conhece: o acesso começa pela recuperação de senha."""
    alfabeto = string.ascii_letters + string.digits + ESPECIAIS
    return "".join(secrets.choice(alfabeto) for _ in range(tamanho))

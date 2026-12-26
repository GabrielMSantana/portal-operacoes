STATUS_USUARIO_DESATIVADO = 0
STATUS_USUARIO_ATIVO = 1
STATUS_USUARIO_PRIMEIRO_ACESSO = 2
STATUS_USUARIO_OVERRIDE_GRUPO = 3  # grupos ajustados por um administrador; a sincronização respeita por 2 dias
STATUS_USUARIO_MANUAL = 4  # cadastrado fora do diretório; a sincronização nunca altera nem remove


def descrever_status(status: int) -> str:
    if status == STATUS_USUARIO_DESATIVADO:
        return "USUARIO DESATIVADO"
    if status == STATUS_USUARIO_MANUAL:
        return "ATIVO MANUAL"
    return "ATIVO"

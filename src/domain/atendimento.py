"""Blocos de controle guardados dentro da descrição do chamado.

O time de desenvolvimento grava o andamento em `[CONTROLE_ATENDIMENTO]` e
`[HISTORICO_ATENDIMENTO]`; as respostas do solicitante vão em `[INTERACOES_SOLICITANTE]`.
"""

CONTROLE = "[CONTROLE_ATENDIMENTO]"
HISTORICO = "[HISTORICO_ATENDIMENTO]"
INTERACOES = "[INTERACOES_SOLICITANTE]"
AGUARDANDO_SOLICITANTE = "aguardando_informacoes"


def contem_bloco_de_controle(descricao: str) -> bool:
    return CONTROLE in descricao or HISTORICO in descricao


def aguardando_solicitante(descricao: str) -> bool:
    marcador = f"\n\n{CONTROLE}\n"
    if marcador not in descricao:
        return False
    bloco = descricao.split(marcador, 1)[1].split(f"\n\n{HISTORICO}", 1)[0]
    for linha in bloco.splitlines():
        texto = linha.strip()
        if texto.lower().startswith("status atendimento:"):
            return texto.split(":", 1)[1].strip().lower() == AGUARDANDO_SOLICITANTE
    return False


def resposta_preserva_atendimento(atual: str, nova: str) -> bool:
    """O solicitante pode mudar o resumo e acrescentar interações, nunca reescrever o que o time registrou."""
    controle_atual, interacoes_atuais = _partes_protegidas(atual)
    controle_novo, interacoes_novas = _partes_protegidas(nova)
    return controle_novo == controle_atual and interacoes_novas.startswith(interacoes_atuais)


def _partes_protegidas(descricao: str) -> tuple[str, str]:
    _, separador, protegido = descricao.partition(f"\n\n{CONTROLE}")
    controle, _, interacoes = (separador + protegido).partition(f"\n\n{INTERACOES}")
    return controle.strip(), interacoes.strip()

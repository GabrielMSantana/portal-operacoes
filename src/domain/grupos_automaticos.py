"""Regra que decide o grupo de acesso a partir da função e do centro de custo.

Funções, centros de custo e códigos são exemplos; a ordem de decisão é esta:
digital, coordenação operacional, desenvolvimento, regra específica por função,
centro de custo e, por último, a função.
"""

from src.domain.entities.colaborador_ativo import ColaboradorAtivo

ADMINISTRADORES = "ADMINISTRADORES DE SISTEMA"
DESENVOLVIMENTO = "DESENVOLVIMENTO"
GRUPO_DIGITAL = "DIGITAL"
COORDENACAO_OPERACIONAL = "COORDENACAO OPERACIONAL"

FUNCOES_COORDENACAO_OPERACIONAL = {
    "COORDENADOR(A) DE OPERACOES PL",
    "COORDENADOR(A) DE OPERACOES JR",
    "ASSISTENTE DE COORDENACAO",
}

FUNCAO_PARA_GRUPO = {
    "ADVOGADO(A)": "JURIDICO",
    "ASSISTENTE JURIDICO": "JURIDICO",
    "ANALISTA FINANCEIRO": "FINANCEIRO",
    "ANALISTA DE RH": "RH",
    "ASSISTENTE DE RH": "RH",
    "ANALISTA DE MARKETING": "MARKETING",
    "ANALISTA DE MIS": "PLANEJAMENTO MIS DADOS",
    "ANALISTA DE PLANEJAMENTO": "PLANEJAMENTO MIS DADOS",
    "GERENTE DE OPERACOES": "GESTAO OPERACIONAL",
    "SUPERVISOR(A) DE OPERACOES": "GESTAO OPERACIONAL",
    "MONITOR DE QUALIDADE": "QUALIDADE",
    "ANALISTA DE INFRAESTRUTURA": "SEGURANCA INFRAESTRUTURA",
    "ANALISTA DE CONTROL DESK": "CONTROL DESK",
    "ASSISTENTE ADMINISTRATIVO": "ADMINISTRATIVO",
    "DIRETOR(A)": "DIRETORIA",
}

FUNCOES_SEM_ACESSO = {
    "OPERADOR(A) DE ATENDIMENTO",
    "ESTAGIARIO",
    "AUXILIAR DE LIMPEZA",
    "PORTEIRO",
    "MOTORISTA",
}

# A ordem importa: a primeira palavra-chave encontrada decide.
GRUPOS_POR_CENTRO_CUSTO = (
    (("JURIDICO",), "JURIDICO"),
    (("FINANCEIRO", "CONTABIL"), "FINANCEIRO"),
    (("RH", "RECRUTAMENTO", "SELECAO"), "RH"),
    (("MARKETING",), "MARKETING"),
    (("MIS", "PLANEJAMENTO", "DADOS"), "PLANEJAMENTO MIS DADOS"),
    (("CRM",), "CRM"),
    (("CONTROL DESK",), "CONTROL DESK"),
    (("QUALIDADE", "TREINAMENTO"), "QUALIDADE"),
    (("ADMINISTRATIVO",), "ADMINISTRATIVO"),
    (("OPERACOES", "COORDENACAO"), "GESTAO OPERACIONAL"),
    (("TI", "INFRAESTRUTURA", "SEGURANCA"), "SEGURANCA INFRAESTRUTURA"),
    (("DESENVOLVIMENTO",), DESENVOLVIMENTO),
)

REGRAS_FUNCAO_CENTRO_CUSTO = {
    "ANALISTA DE SISTEMAS": (
        {"ids": {"101"}, "palavras": ("CRM",), "grupo": "CRM"},
        {"ids": {"102"}, "palavras": ("MIS", "PLANEJAMENTO", "DADOS"), "grupo": "PLANEJAMENTO MIS DADOS"},
    ),
}


def normalizar_texto(valor: object) -> str:
    return " ".join(str(valor or "").strip().upper().split())


def funcao_sem_acesso(*funcoes: str) -> bool:
    return any(normalizar_texto(funcao) in FUNCOES_SEM_ACESSO for funcao in funcoes if funcao)


def determinar_grupos(colaborador: ColaboradorAtivo, grupos_validos: set[str]) -> set[str]:
    candidatos = _candidatos(colaborador)
    return {grupo for grupo in candidatos if grupo in grupos_validos}


def _candidatos(colaborador: ColaboradorAtivo) -> set[str]:
    nm_funcao = normalizar_texto(colaborador.nm_funcao)
    funcao = normalizar_texto(colaborador.desc_funcao)
    if not funcao or funcao_sem_acesso(nm_funcao, funcao):
        return set()
    if GRUPO_DIGITAL in nm_funcao or GRUPO_DIGITAL in funcao:
        return {GRUPO_DIGITAL}
    if funcao in FUNCOES_COORDENACAO_OPERACIONAL:
        return {COORDENACAO_OPERACIONAL}

    grupo_centro = _grupo_por_centro_custo(colaborador)
    if grupo_centro == DESENVOLVIMENTO or funcao == "ASSISTENTE DE DESENVOLVIMENTO":
        return {DESENVOLVIMENTO, ADMINISTRADORES}

    for regra in REGRAS_FUNCAO_CENTRO_CUSTO.get(funcao, ()):
        if colaborador.id_centro_custo in regra["ids"] or _contem_palavra(_texto_centro(colaborador), regra["palavras"]):
            return {str(regra["grupo"])}

    grupo = grupo_centro or FUNCAO_PARA_GRUPO.get(funcao)
    return {grupo} if grupo else set()


def _grupo_por_centro_custo(colaborador: ColaboradorAtivo) -> str | None:
    texto = _texto_centro(colaborador)
    return next((grupo for palavras, grupo in GRUPOS_POR_CENTRO_CUSTO if _contem_palavra(texto, palavras)), None)


def _texto_centro(colaborador: ColaboradorAtivo) -> str:
    return normalizar_texto(f"{colaborador.centro_custo} {colaborador.centro_custo_2}")


def _contem_palavra(texto: str, termos: tuple[str, ...]) -> bool:
    """Compara palavras inteiras, senão "TI" casaria dentro de "LOGISTICA"."""
    return any(f" {termo} " in f" {texto} " for termo in termos)

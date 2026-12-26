def somente_digitos(valor: object) -> str:
    return "".join(char for char in str(valor or "") if char.isdigit())


def normalizar_cpf(valor: object) -> str:
    digitos = somente_digitos(valor)
    return digitos.zfill(11) if digitos else ""

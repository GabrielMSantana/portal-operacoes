import base64
import hashlib
import hmac
import secrets


class ProtetorSenhaScrypt:
    """Hash de senha com scrypt (biblioteca padrão).

    O custo vai gravado junto do hash, então dá para aumentá-lo sem invalidar as senhas antigas.
    """

    def __init__(self, custo: int = 2**15) -> None:
        self.custo = custo

    def gerar_hash(self, senha: str) -> str:
        sal = secrets.token_bytes(16)
        derivado = self._derivar(senha, sal, self.custo)
        return f"scrypt${self.custo}${base64.b64encode(sal).decode()}${base64.b64encode(derivado).decode()}"

    def conferir(self, senha: str, senha_hash: str) -> bool:
        try:
            algoritmo, custo, sal, esperado = senha_hash.split("$")
            if algoritmo != "scrypt":
                return False
            derivado = self._derivar(senha, base64.b64decode(sal), int(custo))
            return hmac.compare_digest(derivado, base64.b64decode(esperado))
        except ValueError:
            return False

    def _derivar(self, senha: str, sal: bytes, custo: int) -> bytes:
        return hashlib.scrypt(senha.encode("utf-8"), salt=sal, n=custo, r=8, p=1, maxmem=256 * custo * 8, dklen=32)

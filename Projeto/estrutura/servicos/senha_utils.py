"""
Hash e verificação de senha, compartilhado entre UsuarioService (cadastro,
troca de senha) e AuthService (login) — extraído pra cá pra evitar que um
importe o outro só por causa dessas duas funções.
"""

from __future__ import annotations

import hashlib
import os
import re

from estrutura.servicos.exceptions import SenhaInvalidaError

# 8+ caracteres, com maiúscula, minúscula, número e caractere especial
_SENHA_REGEX = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}$")


def validar_senha(senha: str) -> None:
    if not _SENHA_REGEX.match(senha):
        raise SenhaInvalidaError(
            "Senha deve ter ao menos 8 caracteres, com maiúscula, minúscula, "
            "número e caractere especial."
        )


def hash_senha(senha: str, salt: bytes | None = None) -> str:
    """
    Hash da senha via PBKDF2-HMAC-SHA256 (usa só a biblioteca padrão do
    Python). Em produção, prefira passlib/argon2 ou bcrypt.
    """
    salt = salt or os.urandom(16)
    hash_bytes = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt, 100_000)
    return f"{salt.hex()}${hash_bytes.hex()}"


def verificar_senha(senha: str, senha_hash: str) -> bool:
    salt_hex, _ = senha_hash.split("$")
    return hash_senha(senha, bytes.fromhex(salt_hex)) == senha_hash

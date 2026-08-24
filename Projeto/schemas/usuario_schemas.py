"""
Schemas Pydantic para validação de entrada/saída da API de Usuário.

Cobre HU1, HU5, HU6, HU9, HU10, HA1, HA2. Ficam separados dos models do
SQLAlchemy (banco/models.py) de propósito: o schema é o contrato com o
mundo externo (o que a API aceita e devolve); o model é a representação
no banco. Nunca expomos `senha_hash` para fora.
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def _validar_cpf(cpf: str) -> str:
    """Valida o CPF pelo algoritmo dos dígitos verificadores.

    Regras aplicadas:
    1. Deve conter exatamente 11 dígitos numéricos.
    2. Não pode ser uma sequência de dígitos iguais (ex: 00000000000).
    3. O 10º e o 11º dígitos são verificados pelo algoritmo oficial da
       Receita Federal.

    Retorna o CPF limpo (somente dígitos) se válido;
    levanta ValueError com mensagem clara caso contrário.
    """
    # Remove pontos e traço para aceitar formatos como "000.000.000-00"
    cpf = cpf.replace(".", "").replace("-", "")

    if not cpf.isdigit() or len(cpf) != 11:
        raise ValueError("CPF deve conter exatamente 11 dígitos numéricos.")

    # Sequências de dígitos iguais (ex: 11111111111) são inválidas
    if len(set(cpf)) == 1:
        raise ValueError("CPF inválido.")

    digitos = [int(d) for d in cpf]

    # Primeiro dígito verificador
    soma = sum(d * (10 - i) for i, d in enumerate(digitos[:9]))
    resto = (soma * 10) % 11
    primeiro = 0 if resto >= 10 else resto
    if primeiro != digitos[9]:
        raise ValueError("CPF inválido.")

    # Segundo dígito verificador
    soma = sum(d * (11 - i) for i, d in enumerate(digitos[:10]))
    resto = (soma * 10) % 11
    segundo = 0 if resto >= 10 else resto
    if segundo != digitos[10]:
        raise ValueError("CPF inválido.")

    return cpf


class UsuarioCreate(BaseModel):
    """HU1 - dados exigidos para criar uma conta."""

    nome: str = Field(min_length=1, max_length=120)
    email: EmailStr
    cpf: str = Field(
        min_length=11,
        max_length=14,  # aceita formato 000.000.000-00 na entrada
        description="CPF do usuário. Aceita somente dígitos (11) ou formato 000.000.000-00.",
    )
    dt_nascimento: date
    login: str = Field(min_length=3, max_length=50)
    senha: str = Field(
        min_length=8,
        description="8+ caracteres, com maiúscula, minúscula, número e caractere especial.",
    )

    @field_validator("cpf")
    @classmethod
    def cpf_valido(cls, v: str) -> str:
        return _validar_cpf(v)


class UsuarioOut(BaseModel):
    """Representação pública de um usuário — nunca inclui a senha."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: EmailStr
    cpf: str
    dt_nascimento: date
    login: str
    pontuacao: int
    acertos: int
    ativo: bool


class UsuarioRankingOut(BaseModel):
    """HU10 - versão enxuta usada no ranking."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    acertos: int
    pontuacao: int
    ativo: bool


class TrocaSenhaIn(BaseModel):
    """HU6 - troca de senha exige confirmar a senha atual."""

    senha_atual: str
    nova_senha: str = Field(min_length=8)


class SaldoOut(BaseModel):
    """HU9 - saldo de pontos do usuário."""

    usuario_id: int
    pontuacao: int


class ResetSenhaAdminIn(BaseModel):
    """HA - reset de senha feito pelo admin em nome de um usuário."""

    nova_senha: str = Field(
        min_length=8,
        description="8+ caracteres, com maiúscula, minúscula, número e caractere especial.",
    )

    @field_validator("nova_senha")
    @classmethod
    def senha_valida(cls, v: str) -> str:
        import re
        if not re.match(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}$", v):
            raise ValueError(
                "Senha deve ter ao menos 8 caracteres, com maiúscula, minúscula, "
                "número e caractere especial."
            )
        return v
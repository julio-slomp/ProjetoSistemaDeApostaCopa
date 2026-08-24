"""
Schemas Pydantic para Partida/Selecao. Cobre HU7, HU8, HA4 e o
encerramento manual de uma partida (definir resultado).
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from banco.enums import ResultadoPartida, StatusPartida


class PartidaCreate(BaseModel):
    """HA4 - cria uma partida manualmente (times por nome)."""

    nome_selecao1: str = Field(min_length=1, max_length=80)
    nome_selecao2: str = Field(min_length=1, max_length=80)
    data_hora: datetime
    odd_vitoria1: float = Field(default=2.0, gt=1.0)
    odd_vitoria2: float = Field(default=2.0, gt=1.0)
    odd_empate: float = Field(default=3.0, gt=1.0)

    @model_validator(mode="after")
    def selecoes_diferentes(self) -> "PartidaCreate":
        if self.nome_selecao1.strip().lower() == self.nome_selecao2.strip().lower():
            raise ValueError("Uma partida não pode ter a mesma seleção nos dois lados.")
        return self


class SelecaoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str


class PartidaOut(BaseModel):
    """HU8 - partida com suas odds atuais."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    selecao1: SelecaoOut
    selecao2: SelecaoOut
    data_hora: datetime
    status: StatusPartida
    odd_vitoria1: float
    odd_vitoria2: float
    odd_empate: float
    resultado: ResultadoPartida | None = None


class FinalizarPartidaIn(BaseModel):
    """Define o resultado final de uma partida (dispara o pagamento das apostas)."""

    resultado: ResultadoPartida


class DetalhesOddsOut(BaseModel):
    """
    HA5 - detalhe de uma partida com a fórmula de odds aplicada:
    apostadores contados por time e as odds resultantes. Diferente de
    HA3 (que lista as apostas individuais), aqui o foco é o agregado.
    """

    partida_id: int
    selecao1: SelecaoOut
    selecao2: SelecaoOut
    apostadores_selecao1: int
    apostadores_selecao2: int
    total_apostadores: int
    odd_vitoria1: float
    odd_vitoria2: float
    odd_empate: float
"""Schemas Pydantic para Aposta. Cobre HU2, HU3, HU4, HA3, HA5."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from banco.enums import StatusAposta, TipoAposta


class ApostaCreate(BaseModel):
    """HU2 - registrar uma nova aposta. O usuário vem do token de sessão."""

    partida_id: int
    tipo_aposta: TipoAposta
    pontos: int = Field(gt=0, description="Quantidade de pontos apostados. Deve ser positiva.")


class ApostaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    id_usuario: int
    id_partida: int
    tipo_aposta: TipoAposta
    pontos_apostados: int
    odd_momento: float
    multiplicador: int
    status: StatusAposta
    ativa: bool
    data_hora_aposta: datetime


class MultiplicarApostaIn(BaseModel):
    """HU4 - novo multiplicador desejado (deve ser maior que o atual)."""

    novo_multiplicador: int = Field(gt=1)
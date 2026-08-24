"""
Traduz o JSON da football-data.org para o vocabulário do nosso domínio.

Fica isolado do cliente HTTP (que só sabe fazer requisições) e do
service (que só conhece nosso domínio, nunca o formato de terceiros).
Se a API externa mudar o formato — ou se um dia vocês trocarem de
provedor — só este arquivo precisa mudar.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from banco.enums import ResultadoPartida, StatusPartida

# Status da football-data.org que ainda aceitam aposta (partida não começou).
_STATUS_API_PARA_STATUS_PARTIDA = {
    "SCHEDULED": StatusPartida.AGENDADA,
    "TIMED": StatusPartida.AGENDADA,
    "IN_PLAY": StatusPartida.EM_ANDAMENTO,
    "PAUSED": StatusPartida.EM_ANDAMENTO,
    "FINISHED": StatusPartida.FINALIZADA,
    # SUSPENDED/POSTPONED/CANCELLED/AWARDED não têm equivalente direto no
    # nosso modelo; tratamos como "ainda não finalizada" por segurança —
    # ver PartidaTeste.mapear_status para o motivo.
    "SUSPENDED": StatusPartida.AGENDADA,
    "POSTPONED": StatusPartida.AGENDADA,
    "CANCELLED": StatusPartida.AGENDADA,
    "AWARDED": StatusPartida.FINALIZADA,
}

_WINNER_PARA_RESULTADO = {
    "HOME_TEAM": ResultadoPartida.VITORIA_SELECAO_1,
    "AWAY_TEAM": ResultadoPartida.VITORIA_SELECAO_2,
    "DRAW": ResultadoPartida.EMPATE,
}


@dataclass(frozen=True)
class TimeExterno:
    id_externo: int
    nome: str


@dataclass(frozen=True)
class PartidaExterna:
    """Representação, já no vocabulário do domínio, de uma partida da API."""

    id_externo: int
    selecao1: TimeExterno
    selecao2: TimeExterno
    data_hora: datetime
    status: StatusPartida
    resultado: ResultadoPartida | None


def mapear_status(status_api: str) -> StatusPartida:
    return _STATUS_API_PARA_STATUS_PARTIDA.get(status_api, StatusPartida.AGENDADA)


def mapear_resultado(match_json: dict[str, Any]) -> ResultadoPartida | None:
    """
    Só existe resultado quando a partida está FINISHED. `score.winner`
    vem como HOME_TEAM / AWAY_TEAM / DRAW.
    """
    if match_json.get("status") != "FINISHED":
        return None
    winner = (match_json.get("score") or {}).get("winner")
    if winner is None:
        return None
    return _WINNER_PARA_RESULTADO.get(winner)


def mapear_partida(match_json: dict[str, Any]) -> PartidaExterna:
    home = match_json["homeTeam"]
    away = match_json["awayTeam"]

    return PartidaExterna(
        id_externo=match_json["id"],
        selecao1=TimeExterno(id_externo=home["id"], nome=home.get("name") or home.get("shortName")),
        selecao2=TimeExterno(id_externo=away["id"], nome=away.get("name") or away.get("shortName")),
        # utcDate vem como "2026-06-20T16:00:00Z"
        data_hora=datetime.strptime(match_json["utcDate"], "%Y-%m-%dT%H:%M:%SZ"),
        status=mapear_status(match_json["status"]),
        resultado=mapear_resultado(match_json),
    )
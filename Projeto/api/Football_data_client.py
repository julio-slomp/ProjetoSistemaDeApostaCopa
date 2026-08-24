"""
Cliente HTTP para a API externa football-data.org (v4).

Responsabilidade única deste módulo: falar HTTP com a API externa e
devolver o JSON cru. Nada de regra de negócio aqui — quem interpreta
o resultado é o `football_data_mapper`, e quem decide o que fazer com
isso é o `PartidaService`. Essa separação é o que permite, por
exemplo, trocar de provedor de API (ex: para a worldcup26.ir) sem
tocar em nenhuma linha da camada de serviço.

Documentação: https://docs.football-data.org/general/v4/index.html
Cadastro p/ pegar a API key gratuita: https://www.football-data.org/client/register
"""

from __future__ import annotations

import os
from typing import Any

import requests

BASE_URL = "https://api.football-data.org/v4"

# Código da competição "Copa do Mundo FIFA" na football-data.org.
COMPETICAO_COPA_DO_MUNDO = "WC"

# Free tier: 10 requisições por minuto — não precisamos de mais que isso
# para sincronizar os jogos da copa periodicamente.
TIMEOUT_SEGUNDOS = 10


class FootballDataApiError(Exception):
    """Erro de comunicação com a API externa (rede, HTTP, autenticação)."""


class FootballDataClient:
    def __init__(self, api_key: str | None = None, session: requests.Session | None = None):
        self.api_key = api_key or os.getenv("FOOTBALL_DATA_API_KEY")
        if not self.api_key:
            raise FootballDataApiError(
                "FOOTBALL_DATA_API_KEY não configurada. Crie uma chave grátis em "
                "https://www.football-data.org/client/register e defina a "
                "variável de ambiente FOOTBALL_DATA_API_KEY."
            )
        self._session = session or requests.Session()

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{BASE_URL}{path}"
        try:
            resp = self._session.get(
                url,
                headers={"X-Auth-Token": self.api_key},
                params=params,
                timeout=TIMEOUT_SEGUNDOS,
            )
        except requests.RequestException as exc:
            raise FootballDataApiError(f"Falha de conexão com {url}: {exc}") from exc

        if resp.status_code == 429:
            raise FootballDataApiError(
                "Limite de requisições da football-data.org excedido "
                "(free tier: 10 chamadas/minuto). Tente novamente em instantes."
            )
        if resp.status_code == 403:
            raise FootballDataApiError(
                "Acesso negado pela football-data.org: verifique a API key ou "
                "se a competição está disponível no seu plano."
            )
        if not resp.ok:
            raise FootballDataApiError(
                f"Erro {resp.status_code} da football-data.org em {url}: {resp.text[:200]}"
            )

        try:
            return resp.json()
        except ValueError as exc:
            raise FootballDataApiError(f"Resposta inválida (não é JSON) de {url}") from exc

    def listar_partidas_da_copa(self, status: str | None = None) -> list[dict[str, Any]]:
        """
        Retorna as partidas da Copa do Mundo 2026.

        `status` filtra por SCHEDULED, TIMED, IN_PLAY, PAUSED, FINISHED,
        SUSPENDED, POSTPONED, CANCELLED (ver enum da API). Sem filtro,
        retorna todas.
        """
        params = {"status": status} if status else None
        data = self._get(f"/competitions/{COMPETICAO_COPA_DO_MUNDO}/matches", params=params)
        return data.get("matches", [])

    def buscar_partida(self, id_externo: int) -> dict[str, Any]:
        """Detalhe de uma partida específica pelo id da API externa."""
        return self._get(f"/matches/{id_externo}")
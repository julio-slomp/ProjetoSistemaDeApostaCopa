"""
Enums usados pelos models do sistema de apostas.

Ficam separados dos models porque são reaproveitados tanto pelo SQLAlchemy
(persistência) quanto, futuramente, pelos schemas Pydantic (validação de
entrada/saída da API) — evita duplicar as mesmas constantes em dois lugares.
"""

from enum import Enum


class TipoAposta(str, Enum):
    """
    Em qual time o usuário apostou.

    Não existe opção de apostar em empate: se a partida terminar empatada,
    todas as apostas dela são devolvidas (ver ResultadoPartida.EMPATE),
    então não faz sentido oferecer "empate" como palpite.
    """

    VITORIA_SELECAO_1 = "vitoria1"
    VITORIA_SELECAO_2 = "vitoria2"


class StatusAposta(str, Enum):
    """Situação atual de uma aposta específica."""

    PENDENTE = "pendente"   # partida ainda não aconteceu / não terminou
    GANHOU = "ganhou"
    PERDEU = "perdeu"
    DEVOLVIDA = "devolvida"  # partida empatou -> pontos devolvidos (regra de negócio)


class StatusPartida(str, Enum):
    """Situação atual de uma partida."""

    AGENDADA = "agendada"
    EM_ANDAMENTO = "em_andamento"
    FINALIZADA = "finalizada"


class ResultadoPartida(str, Enum):
    """Resultado final de uma partida (só é preenchido quando finalizada)."""

    VITORIA_SELECAO_1 = "vitoria1"
    VITORIA_SELECAO_2 = "vitoria2"
    EMPATE = "empate"
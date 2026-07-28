
from enum import Enum


class TipoAposta(str, Enum):
    """Em qual resultado da partida o usuário apostou."""

    VITORIA_SELECAO_1 = "vitoria1"
    VITORIA_SELECAO_2 = "vitoria2"
    EMPATE = "empate"


class StatusAposta(str, Enum):
    """Situação atual de uma aposta específica."""

    PENDENTE = "pendente"   
    GANHOU = "ganhou"
    PERDEU = "perdeu"
    DEVOLVIDA = "devolvida"  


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

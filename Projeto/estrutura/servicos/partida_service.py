"""
Camada de serviço para Partida e Selecao.

Cobre: HU7 (histórico de jogos de uma seleção), HU8 (apostas ativas),
HA4 (criar partida a partir da API externa), e o fechamento de uma
partida (definir resultado e disparar a resolução das apostas).
"""

from datetime import datetime

from sqlalchemy.orm import Session

from api.Football_data_client import FootballDataClient
from api.Football_data_mapper import PartidaExterna, mapear_partida, mapear_resultado
from banco.enums import ResultadoPartida, StatusPartida
from banco.models import Partida, Selecao
from estrutura.repositorios.aposta_repository import ApostaRepository
from estrutura.repositorios.partida_repository import PartidaRepository
from estrutura.repositorios.selecao_repository import SelecaoRepository
from estrutura.servicos.aposta_service import ApostaService

ODD_PADRAO_INICIAL = 2.0
ODD_EMPATE_PADRAO = 3.0


class PartidaService:
    def __init__(self, db: Session, football_client: FootballDataClient | None = None):
        self.db = db
        self.repo = PartidaRepository(db)
        self.selecao_repo = SelecaoRepository(db)
        self.aposta_repo = ApostaRepository(db)
        self.aposta_service = ApostaService(db)
        # Injeção opcional: fica None até alguém chamar sincronizar_copa_2026()
        # ou atualizar_resultados(), então testes e usos que não mexem com a
        # API externa não precisam de FOOTBALL_DATA_API_KEY configurada.
        self._football_client = football_client

    def criar_partida(
        self,
        nome_selecao1: str,
        nome_selecao2: str,
        data_hora: datetime,
        odd_vitoria1: float = 2.0,
        odd_vitoria2: float = 2.0,
        odd_empate: float = 3.0,
    ) -> Partida:
        """
        HA4 - cria a partida a partir dos dados vindos da API externa de
        futebol (o admin informa os times/horário; a integração real com
        a API entraria aqui). Cria a Selecao automaticamente se ela ainda
        não existir no banco.
        """
        if nome_selecao1.strip().lower() == nome_selecao2.strip().lower():
            raise ValueError("Uma partida não pode ter a mesma seleção nos dois lados.")

        selecao1 = self.selecao_repo.get_by_nome(
            nome_selecao1
        ) or self.selecao_repo.add(Selecao(nome=nome_selecao1))
        selecao2 = self.selecao_repo.get_by_nome(
            nome_selecao2
        ) or self.selecao_repo.add(Selecao(nome=nome_selecao2))
        self.db.flush()

        partida = Partida(
            id_selecao1=selecao1.id,
            id_selecao2=selecao2.id,
            odd_vitoria1=odd_vitoria1,
            odd_vitoria2=odd_vitoria2,
            odd_empate=odd_empate,
            data_hora=data_hora,
            status=StatusPartida.AGENDADA,
        )
        self.repo.add(partida)
        self.repo.commit()
        return partida

    def apostas_ativas(self) -> list[Partida]:
        """HU8 - lista as partidas ainda abertas para apostas, com suas odds."""
        return self.repo.get_ativas()

    def historico_da_selecao(self, selecao_id: int) -> list[Partida]:
        """HU7 - jogos já finalizados de uma seleção, para ajudar a decidir a aposta."""
        return self.repo.get_finalizadas_por_selecao(selecao_id)

    def partidas_finalizadas(self) -> list[Partida]:
        """Todas as partidas já encerradas, com seu resultado final."""
        return self.repo.get_finalizadas()

    def finalizar_partida(self, partida_id: int, resultado: ResultadoPartida) -> Partida:
        """
        Define o resultado final da partida e resolve (paga/recusa/devolve)
        todas as apostas ativas ligadas a ela. Ver
        ApostaService.resolver_apostas para o detalhe de cada caso.
        """
        partida = self.repo.get(partida_id)
        if partida is None:
            raise ValueError("Partida não encontrada.")

        partida.status = StatusPartida.FINALIZADA
        partida.resultado = resultado
        self.repo.commit()

        apostas = self.aposta_repo.get_apostas_ativas_da_partida(partida_id)
        self.aposta_service.resolver_apostas(apostas, resultado)
        return partida

    # ------------------------------------------------------------------
    # Integração com a API externa (football-data.org) — HA4 / HU7
    # ------------------------------------------------------------------

    @property
    def football_client(self) -> FootballDataClient:
        if self._football_client is None:
            self._football_client = FootballDataClient()
        return self._football_client

    def _obter_ou_criar_selecao(self, id_externo: int, nome: str) -> Selecao:
        selecao = self.selecao_repo.get_by_id_externo(id_externo)
        if selecao is not None:
            return selecao

        # Pode já existir uma seleção cadastrada manualmente com esse nome
        # (ex: criada via criar_partida antes de existir sincronização) —
        # nesse caso só completamos o id_externo, sem duplicar.
        selecao = self.selecao_repo.get_by_nome(nome)
        if selecao is not None:
            selecao.id_externo = id_externo
            return selecao

        return self.selecao_repo.add(Selecao(nome=nome, id_externo=id_externo))

    def _criar_partida_a_partir_da_api(self, partida_externa: PartidaExterna) -> Partida:
        selecao1 = self._obter_ou_criar_selecao(
            partida_externa.selecao1.id_externo, partida_externa.selecao1.nome
        )
        selecao2 = self._obter_ou_criar_selecao(
            partida_externa.selecao2.id_externo, partida_externa.selecao2.nome
        )
        self.db.flush()  # garante que selecao1.id/selecao2.id já existem

        partida = Partida(
            id_selecao1=selecao1.id,
            id_selecao2=selecao2.id,
            id_externo=partida_externa.id_externo,
            odd_vitoria1=ODD_PADRAO_INICIAL,
            odd_vitoria2=ODD_PADRAO_INICIAL,
            odd_empate=ODD_EMPATE_PADRAO,
            data_hora=partida_externa.data_hora,
            status=partida_externa.status,
        )
        return self.repo.add(partida)

    def sincronizar_copa_2026(self) -> list[Partida]:
        """
        HA4 - busca os jogos da Copa do Mundo 2026 na football-data.org e
        cria no banco as partidas que ainda não existem (identificadas
        pelo id_externo). Partidas já conhecidas não são duplicadas nem
        alteradas aqui — para atualizar resultado use atualizar_resultados().

        Retorna só as partidas novas que foram criadas nesta chamada.
        """
        matches_json = self.football_client.listar_partidas_da_copa()
        novas: list[Partida] = []

        for match_json in matches_json:
            partida_externa = mapear_partida(match_json)
            if self.repo.get_by_id_externo(partida_externa.id_externo) is not None:
                continue  # já sincronizada antes
            novas.append(self._criar_partida_a_partir_da_api(partida_externa))

        self.repo.commit()
        return novas

    def atualizar_resultados(self) -> list[Partida]:
        """
        Para cada partida sincronizada da API que ainda não está com
        status FINALIZADA no nosso banco, consulta o resultado atual na
        football-data.org. Quando a partida já terminou lá, finaliza no
        nosso sistema (o que dispara o pagamento/recusa/devolução das
        apostas via finalizar_partida -> ApostaService.resolver_apostas).

        Retorna as partidas que foram finalizadas nesta chamada.
        """
        finalizadas: list[Partida] = []

        for partida in self.repo.get_nao_finalizadas_com_id_externo():
            match_json = self.football_client.buscar_partida(partida.id_externo)
            resultado = mapear_resultado(match_json)
            if resultado is None:
                continue  # ainda não terminou na API

            self.finalizar_partida(partida.id, resultado)
            finalizadas.append(partida)

        return finalizadas
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from banco.enums import StatusPartida
from banco.models import Partida
from estrutura.repositorios.base_repository import BaseRepository


class PartidaRepository(BaseRepository[Partida]):
    def __init__(self, db: Session):
        super().__init__(db, Partida)

    def get_ativas(self) -> list[Partida]:
        """HU8 - partidas com apostas ainda em aberto."""
        stmt = select(Partida).where(
            Partida.status.in_([StatusPartida.AGENDADA, StatusPartida.EM_ANDAMENTO])
        )
        return list(self.db.scalars(stmt).all())

    def get_finalizadas_por_selecao(self, selecao_id: int) -> list[Partida]:
        """HU7 - histórico de jogos já finalizados de uma seleção."""
        stmt = select(Partida).where(
            Partida.status == StatusPartida.FINALIZADA,
            or_(Partida.id_selecao1 == selecao_id, Partida.id_selecao2 == selecao_id),
        )
        return list(self.db.scalars(stmt).all())

    def get_finalizadas(self) -> list[Partida]:
        """Todas as partidas já finalizadas, mais recentes primeiro."""
        stmt = (
            select(Partida)
            .where(Partida.status == StatusPartida.FINALIZADA)
            .order_by(Partida.data_hora.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_by_id_externo(self, id_externo: int) -> Partida | None:
        return self.db.scalar(select(Partida).where(Partida.id_externo == id_externo))

    def get_nao_finalizadas_com_id_externo(self) -> list[Partida]:
        """
        Partidas já sincronizadas da API que ainda não foram marcadas como
        finalizadas no nosso banco — candidatas a ter o resultado
        atualizado na próxima sincronização.
        """
        stmt = select(Partida).where(
            Partida.status != StatusPartida.FINALIZADA,
            Partida.id_externo.is_not(None),
        )
        return list(self.db.scalars(stmt).all())
from sqlalchemy import select
from sqlalchemy.orm import Session

from banco.models import Aposta
from estrutura.repositorios.base_repository import BaseRepository


class ApostaRepository(BaseRepository[Aposta]):
    def __init__(self, db: Session):
        super().__init__(db, Aposta)

    def get_apostas_ativas_da_partida(self, partida_id: int) -> list[Aposta]:
        """
        HA3/HA5 - apostas em aberto de uma partida (times, quantidade de
        apostadores e odds). Também usado para recalcular odds e para
        resolver a partida quando ela termina.
        """
        stmt = select(Aposta).where(
            Aposta.id_partida == partida_id, Aposta.ativa.is_(True)
        )
        return list(self.db.scalars(stmt).all())

    def get_apostas_do_usuario(self, usuario_id: int) -> list[Aposta]:
        stmt = select(Aposta).where(Aposta.id_usuario == usuario_id)
        return list(self.db.scalars(stmt).all())

from sqlalchemy import select
from sqlalchemy.orm import Session

from banco.models import Selecao
from estrutura.repositorios.base_repository import BaseRepository


class SelecaoRepository(BaseRepository[Selecao]):
    def __init__(self, db: Session):
        super().__init__(db, Selecao)

    def get_by_nome(self, nome: str) -> Selecao | None:
        return self.db.scalar(select(Selecao).where(Selecao.nome == nome))

    def get_by_id_externo(self, id_externo: int) -> Selecao | None:
        return self.db.scalar(select(Selecao).where(Selecao.id_externo == id_externo))
from sqlalchemy import select
from sqlalchemy.orm import Session

from banco.models import Administrador
from estrutura.repositorios.base_repository import BaseRepository


class AdministradorRepository(BaseRepository[Administrador]):
    def __init__(self, db: Session):
        super().__init__(db, Administrador)

    def get_by_login(self, login: str) -> Administrador | None:
        return self.db.scalar(
            select(Administrador).where(Administrador.login == login)
        )

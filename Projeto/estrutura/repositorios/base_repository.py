"""
Repositório genérico (Generic Repository Pattern).

Concentra as operações de CRUD comuns a todas as entidades, para que os
repositórios especializados (UsuarioRepository, PartidaRepository etc.)
só precisem implementar consultas específicas do seu domínio.
"""

from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from banco.models import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    def __init__(self, db: Session, model: type[ModelType]):
        self.db = db
        self.model = model

    def get(self, id: int) -> ModelType | None:
        return self.db.get(self.model, id)

    def get_all(self) -> list[ModelType]:
        return list(self.db.scalars(select(self.model)).all())

    def add(self, obj: ModelType) -> ModelType:
        self.db.add(obj)
        self.db.flush()  # gera o ID sem precisar commitar ainda
        return obj

    def delete(self, obj: ModelType) -> None:
        self.db.delete(obj)

    def commit(self) -> None:
        self.db.commit()

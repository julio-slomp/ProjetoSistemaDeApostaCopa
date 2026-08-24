"""Repositório de Sessão (login/logout de Usuário)."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from banco.models import Sessao
from estrutura.repositorios.base_repository import BaseRepository


class SessaoRepository(BaseRepository[Sessao]):
    def __init__(self, db: Session):
        super().__init__(db, Sessao)

    def get_by_token(self, token: str) -> Sessao | None:
        stmt = select(Sessao).where(Sessao.token == token)
        return self.db.scalars(stmt).first()

    def deletar_por_token(self, token: str) -> None:
        self.db.execute(delete(Sessao).where(Sessao.token == token))
        self.db.commit()

    def deletar_todas_do_usuario(self, usuario_id: int) -> None:
        """Usado ao cancelar participação (HU5): derruba todas as sessões ativas."""
        self.db.execute(delete(Sessao).where(Sessao.id_usuario == usuario_id))

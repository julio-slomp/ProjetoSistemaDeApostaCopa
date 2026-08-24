from sqlalchemy import select
from sqlalchemy.orm import Session

from banco.models import Usuario
from estrutura.repositorios.base_repository import BaseRepository


class UsuarioRepository(BaseRepository[Usuario]):
    def __init__(self, db: Session):
        super().__init__(db, Usuario)

    def get_by_cpf(self, cpf: str) -> Usuario | None:
        return self.db.scalar(select(Usuario).where(Usuario.cpf == cpf))

    def get_by_login(self, login: str) -> Usuario | None:
        return self.db.scalar(select(Usuario).where(Usuario.login == login))

    def get_by_email(self, email: str) -> Usuario | None:
        return self.db.scalar(select(Usuario).where(Usuario.email == email))

    def ranking_por_acertos(self, limite: int = 20) -> list[Usuario]:
        """
        HU10 - ranking de apostadores por acerto de palpites.

        Inclui usuários inativos (que cancelaram a participação via HU5):
        a regra de negócio do desafio é explícita — "o usuário permanece
        no ranking" mesmo após cancelar. Só não aparecem aqui os usuários
        que já foram excluídos por zerar a pontuação (HU9).
        """
        stmt = (
            select(Usuario)
            .order_by(Usuario.acertos.desc())
            .limit(limite)
        )
        return list(self.db.scalars(stmt).all())


import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from banco.models import Base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./apostas_copa.db")


connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    """Cria todas as tabelas no banco, caso ainda não existam."""
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    Fornece uma sessão de banco de dados e garante que ela seja fechada
    ao final do uso (padrão de projeto comum em APIs, ex: FastAPI Depends).
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

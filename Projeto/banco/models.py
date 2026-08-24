from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from banco.enums import ResultadoPartida, StatusAposta, StatusPartida, TipoAposta


class Base(DeclarativeBase):
    pass


class Usuario(Base):
    __tablename__ = "usuario"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    cpf: Mapped[str] = mapped_column(String(11), unique=True, nullable=False)
    dt_nascimento: Mapped[date] = mapped_column(Date, nullable=False)
    login: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    pontuacao: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    acertos: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    apostas: Mapped[list["Aposta"]] = relationship(
        back_populates="usuario", cascade="all, delete-orphan"
    )
    sessoes: Mapped[list["Sessao"]] = relationship(
        back_populates="usuario", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Usuario id={self.id} login={self.login!r} pontuacao={self.pontuacao}>"


class Sessao(Base):
    """
    Sessão de login de um Usuário (não do Administrador, que usa a
    ADMIN_API_KEY fixa). Um token opaco e aleatório identifica a sessão;
    "logout" é simplesmente apagar essa linha, o que invalida o token na
    hora — diferente de um JWT stateless, aqui dá pra realmente revogar
    o acesso, incluindo automaticamente quando o usuário é excluído
    (cascade) ou quando ele cancela a participação.
    """

    __tablename__ = "sessao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id"), nullable=False)
    criada_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    usuario: Mapped["Usuario"] = relationship(back_populates="sessoes")

    def __repr__(self) -> str:
        return f"<Sessao id={self.id} usuario={self.id_usuario}>"


class Administrador(Base):
    __tablename__ = "administrador"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    cpf: Mapped[str] = mapped_column(String(11), unique=True, nullable=False)
    dt_nascimento: Mapped[date] = mapped_column(Date, nullable=False)
    login: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    def __repr__(self) -> str:
        return f"<Administrador id={self.id} login={self.login!r}>"


class Selecao(Base):
    __tablename__ = "selecao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)

    # id do time na API externa (football-data.org). Permite reconhecer a
    # mesma seleção em sincronizações futuras sem depender do nome vir
    # escrito de forma idêntica toda vez.
    id_externo: Mapped[int | None] = mapped_column(
        Integer, unique=True, nullable=True
    )

    def __repr__(self) -> str:
        return f"<Selecao id={self.id} nome={self.nome!r}>"


class Partida(Base):
    __tablename__ = "partida"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_selecao1: Mapped[int] = mapped_column(ForeignKey("selecao.id"), nullable=False)
    id_selecao2: Mapped[int] = mapped_column(ForeignKey("selecao.id"), nullable=False)

    # id da partida na API externa (football-data.org). Usado para
    # sincronizar sem criar duplicata e para depois buscar o resultado
    # dessa mesma partida.
    id_externo: Mapped[int | None] = mapped_column(
        Integer, unique=True, nullable=True
    )

    odd_vitoria1: Mapped[float] = mapped_column(Float, nullable=False)
    odd_vitoria2: Mapped[float] = mapped_column(Float, nullable=False)
    odd_empate: Mapped[float] = mapped_column(Float, nullable=False)

    data_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[StatusPartida] = mapped_column(
        Enum(StatusPartida), default=StatusPartida.AGENDADA, nullable=False
    )
   
    resultado: Mapped[ResultadoPartida | None] = mapped_column(
        Enum(ResultadoPartida), nullable=True
    )

    selecao1: Mapped["Selecao"] = relationship(foreign_keys=[id_selecao1])
    selecao2: Mapped["Selecao"] = relationship(foreign_keys=[id_selecao2])
    apostas: Mapped[list["Aposta"]] = relationship(
        back_populates="partida", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Partida id={self.id} status={self.status}>"


class Aposta(Base):
    __tablename__ = "aposta"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id"), nullable=False)
    id_partida: Mapped[int] = mapped_column(ForeignKey("partida.id"), nullable=False)
    tipo_aposta: Mapped[TipoAposta] = mapped_column(Enum(TipoAposta), nullable=False)
    pontos_apostados: Mapped[int] = mapped_column(Integer, nullable=False)
    odd_momento: Mapped[float] = mapped_column(Float, nullable=False)
    multiplicador: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    status: Mapped[StatusAposta] = mapped_column(
        Enum(StatusAposta), default=StatusAposta.PENDENTE, nullable=False
    )
    data_hora_aposta: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    ativa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    usuario: Mapped["Usuario"] = relationship(back_populates="apostas")
    partida: Mapped["Partida"] = relationship(back_populates="apostas")

    def __repr__(self) -> str:
        return (
            f"<Aposta id={self.id} usuario={self.id_usuario} "
            f"partida={self.id_partida} status={self.status}>"
        )
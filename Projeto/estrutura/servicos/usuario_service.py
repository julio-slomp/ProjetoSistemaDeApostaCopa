"""
Camada de serviço para as regras de negócio ligadas ao Usuário.

Cobre: HU1 (cadastro), HU5 (cancelar participação), HU6 (trocar senha),
HU9 (consultar saldo), HU10 (ranking), HA1 (listar usuários),
HA2 (buscar por CPF).
"""

from datetime import date

from sqlalchemy.orm import Session

from banco.models import Usuario
from estrutura.repositorios.sessao_repository import SessaoRepository
from estrutura.repositorios.usuario_repository import UsuarioRepository
from estrutura.servicos.exceptions import IdadeMinimaError, RegistroJaExisteError, SenhaInvalidaError
from estrutura.servicos.senha_utils import hash_senha, validar_senha, verificar_senha

IDADE_MINIMA = 18
PONTUACAO_INICIAL = 100


def _calcular_idade(dt_nascimento: date) -> int:
    hoje = date.today()
    fez_aniversario_este_ano = (hoje.month, hoje.day) >= (
        dt_nascimento.month,
        dt_nascimento.day,
    )
    return hoje.year - dt_nascimento.year - (0 if fez_aniversario_este_ano else 1)


class UsuarioService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = UsuarioRepository(db)

    def cadastrar(
        self,
        nome: str,
        email: str,
        cpf: str,
        dt_nascimento: date,
        login: str,
        senha: str,
    ) -> Usuario:
        """HU1 - cria conta nova. Regras: 18+, senha forte, pontuação inicial 100."""
        if _calcular_idade(dt_nascimento) < IDADE_MINIMA:
            raise IdadeMinimaError("Só podem se cadastrar maiores de 18 anos.")

        if (
            self.repo.get_by_cpf(cpf)
            or self.repo.get_by_email(email)
            or self.repo.get_by_login(login)
        ):
            raise RegistroJaExisteError("CPF, e-mail ou login já cadastrados.")

        validar_senha(senha)

        usuario = Usuario(
            nome=nome,
            email=email,
            cpf=cpf,
            dt_nascimento=dt_nascimento,
            login=login,
            senha_hash=hash_senha(senha),
            pontuacao=PONTUACAO_INICIAL,
            acertos=0,
            ativo=True,
        )
        self.repo.add(usuario)
        self.repo.commit()
        return usuario

    def trocar_senha(self, usuario_id: int, senha_atual: str, nova_senha: str) -> Usuario:
        """HU6 - troca de senha, validando a senha atual antes de aceitar a nova."""
        usuario = self.repo.get(usuario_id)
        if usuario is None:
            raise ValueError("Usuário não encontrado.")
        if not verificar_senha(senha_atual, usuario.senha_hash):
            raise SenhaInvalidaError("Senha atual incorreta.")

        validar_senha(nova_senha)
        usuario.senha_hash = hash_senha(nova_senha)
        self.repo.commit()
        return usuario

    def cancelar_participacao(self, usuario_id: int) -> Usuario:
        """
        HU5 - marca o usuário como inativo (soft delete). Ele perde acesso
        ao sistema de apostas, mas continua aparecendo no ranking (regra
        de negócio explícita do desafio). Também derruba qualquer sessão
        ativa dele, já que "sem acesso ao sistema" inclui não continuar
        logado com o token que ele já tinha.
        """
        usuario = self.repo.get(usuario_id)
        if usuario is None:
            raise ValueError("Usuário não encontrado.")
        usuario.ativo = False
        SessaoRepository(self.db).deletar_todas_do_usuario(usuario_id)
        self.repo.commit()
        return usuario

    def consultar_saldo(self, usuario_id: int) -> int:
        """HU9 - saldo de pontos do usuário."""
        usuario = self.repo.get(usuario_id)
        if usuario is None:
            raise ValueError("Usuário não encontrado.")
        return usuario.pontuacao

    def ranking_por_acertos(self, limite: int = 20) -> list[Usuario]:
        """HU10 - ranking de apostadores por acerto de palpites."""
        return self.repo.ranking_por_acertos(limite)

    def listar_todos(self) -> list[Usuario]:
        """HA1 - listagem de todos os usuários (para análise do admin)."""
        return self.repo.get_all()

    def buscar_por_cpf(self, cpf: str) -> Usuario | None:
        """HA2 - pesquisa de usuário pelo CPF."""
        return self.repo.get_by_cpf(cpf)

    def reset_senha_admin(self, usuario_id: int, nova_senha: str) -> Usuario:
        """HA - admin redefine a senha de um usuário sem precisar da senha atual.

        Também invalida todas as sessões ativas do usuário, forçando um
        novo login com a senha redefinida — evita que um token antigo
        continue funcionando após o reset.
        """
        usuario = self.repo.get(usuario_id)
        if usuario is None:
            raise ValueError("Usuário não encontrado.")

        validar_senha(nova_senha)
        usuario.senha_hash = hash_senha(nova_senha)
        SessaoRepository(self.db).deletar_todas_do_usuario(usuario_id)
        self.repo.commit()
        return usuario
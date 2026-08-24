"""
Login/logout de Usuário. Separado de UsuarioService de propósito: aqui
é sobre *provar quem você é* (autenticação); UsuarioService é sobre
*o que você pode fazer depois de provado* (regras de negócio).

Não confundir com a autenticação de Administrador (seguranca/admin_auth.py),
que usa uma API key fixa em vez de login por usuário/senha — o desafio
não pede uma tabela de sessão para admins, só para o fluxo de usuário
comum (HU1/HU5/HU6 e o login em si, que aparece implícito no roteiro de
apresentação).
"""

from __future__ import annotations

import secrets

from sqlalchemy.orm import Session

from banco.models import Sessao, Usuario
from estrutura.repositorios.sessao_repository import SessaoRepository
from estrutura.repositorios.usuario_repository import UsuarioRepository
from estrutura.servicos.exceptions import CredenciaisInvalidasError, UsuarioInativoError
from estrutura.servicos.senha_utils import verificar_senha


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.usuario_repo = UsuarioRepository(db)
        self.sessao_repo = SessaoRepository(db)

    def login(self, login: str, senha: str) -> tuple[str, Usuario]:
        """
        Autentica por login+senha e abre uma sessão nova. Não diferencia
        na mensagem de erro entre "login não existe" e "senha errada"
        (evita dar pista pra quem está tentando adivinhar credenciais).
        """
        usuario = self.usuario_repo.get_by_login(login)
        if usuario is None or not verificar_senha(senha, usuario.senha_hash):
            raise CredenciaisInvalidasError("Login ou senha inválidos.")

        if not usuario.ativo:
            # Mensagem diferente aqui é aceitável: a pessoa já provou a
            # senha, então não há mais nada a esconder sobre a conta.
            raise UsuarioInativoError(
                "Esta conta cancelou a participação e não pode mais logar."
            )

        token = secrets.token_urlsafe(32)
        self.sessao_repo.add(Sessao(token=token, id_usuario=usuario.id))
        self.sessao_repo.commit()
        return token, usuario

    def logout(self, token: str) -> None:
        """Invalida a sessão — o token para de funcionar imediatamente."""
        self.sessao_repo.deletar_por_token(token)

    def usuario_por_token(self, token: str) -> Usuario | None:
        sessao = self.sessao_repo.get_by_token(token)
        if sessao is None:
            return None
        return self.usuario_repo.get(sessao.id_usuario)

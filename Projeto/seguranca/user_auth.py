"""
Autenticação de Usuário comum via token de sessão (diferente de
seguranca/admin_auth.py, que é a API key fixa do Administrador).

Uso nas rotas: `usuario: Usuario = Depends(usuario_logado)`. O FastAPI
injeta o Usuario já resolvido; a rota nunca aceita um `usuario_id` vindo
do cliente para decidir "em nome de quem" agir — a identidade vem sempre
do token, então ninguém consegue agir como outro usuário só trocando um
número na URL/corpo da requisição.
"""

from __future__ import annotations

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from banco.database import get_db
from banco.models import Usuario
from estrutura.servicos.auth_service import AuthService

_bearer_scheme = HTTPBearer(auto_error=False, description="Token obtido em POST /auth/login")


def usuario_logado(
    credenciais: HTTPAuthorizationCredentials | None = Security(_bearer_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    if credenciais is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Faça login em /auth/login e envie o token no header Authorization: Bearer <token>.",
        )

    usuario = AuthService(db).usuario_por_token(credenciais.credentials)
    if usuario is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sessão inválida ou expirada.")

    if not usuario.ativo:
        # Defensivo: cancelar_participacao já derruba a sessão, então isso
        # só dispararia se alguém zerar o campo `ativo` direto no banco.
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Esta conta está inativa.")

    return usuario

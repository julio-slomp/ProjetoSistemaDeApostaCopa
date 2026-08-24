"""Rotas de autenticação de Usuário — login e logout."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from banco.database import get_db
from banco.models import Usuario
from estrutura.servicos.auth_service import AuthService
from schemas.auth_schemas import LoginIn, LoginOut

router = APIRouter(prefix="/auth", tags=["autenticação"])
_bearer_scheme = HTTPBearer(auto_error=False)


@router.post("/login", response_model=LoginOut)
def login(dados: LoginIn, db: Session = Depends(get_db)):
    """
    Autentica o usuário e devolve um token de sessão. Envie esse token
    nas próximas chamadas como header: Authorization: Bearer <token>
    """
    token, usuario = AuthService(db).login(dados.login, dados.senha)
    return LoginOut(token=token, usuario=usuario)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    credenciais: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
):
    """Encerra a sessão atual — o token enviado para de funcionar."""
    if credenciais is not None:
        AuthService(db).logout(credenciais.credentials)

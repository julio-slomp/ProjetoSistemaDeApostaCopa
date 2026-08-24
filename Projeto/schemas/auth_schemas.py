"""Schemas Pydantic para login/logout de Usuário."""

from __future__ import annotations

from pydantic import BaseModel

from schemas.usuario_schemas import UsuarioOut


class LoginIn(BaseModel):
    login: str
    senha: str


class LoginOut(BaseModel):
    token: str
    usuario: UsuarioOut

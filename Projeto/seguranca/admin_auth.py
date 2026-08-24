"""
Autenticação das rotas de administrador (HA1-HA5 e ações que afetam
todo mundo, como finalizar uma partida).

Deliberadamente simples: uma API key fixa, configurada via variável de
ambiente `ADMIN_API_KEY`, enviada no header `X-Admin-Key`. Não é um
sistema de login completo (isso exigiria sessão/JWT por admin, tabela
`Administrador` com senha etc.) — é o suficiente para impedir que
qualquer pessoa não autorizada finalize partidas, sincronize a Copa ou
liste todos os usuários, que é o risco real aqui.

Se quiser evoluir depois: trocar por um login real (POST /admin/login
validando contra a tabela `Administrador` já existente em banco/models.py
e emitindo um JWT) sem precisar mudar as rotas — só o `verificar_admin`.
"""

from __future__ import annotations

import os
import secrets

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

_api_key_header = APIKeyHeader(name="X-Admin-Key", auto_error=False)


def verificar_admin(chave_enviada: str | None = Security(_api_key_header)) -> None:
    chave_esperada = os.getenv("ADMIN_API_KEY")

    if not chave_esperada:
        # Servidor mal configurado: melhor recusar tudo do que deixar
        # rota de admin aberta por engano.
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "ADMIN_API_KEY não configurada no servidor.",
        )

    if not chave_enviada or not secrets.compare_digest(chave_enviada, chave_esperada):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Credenciais de administrador ausentes ou inválidas.",
            headers={"WWW-Authenticate": "X-Admin-Key"},
        )

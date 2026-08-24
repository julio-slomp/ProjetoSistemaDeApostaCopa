"""
Ponto de entrada da API REST do Sistema de Apostas nos Jogos da Copa.

Roda com:
    uvicorn main:app --reload

Documentação interativa gerada automaticamente em /docs (Swagger) e
/redoc, sem precisar escrever nada a mais — recurso nativo do FastAPI.
"""

from __future__ import annotations

from dotenv import load_dotenv

load_dotenv()  # carrega o .env antes de qualquer outro módulo ler variáveis de ambiente

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from banco.database import init_db
from estrutura.servicos.exceptions import (
    ApostaNaoEncontradaError,
    CredenciaisInvalidasError,
    PartidaNaoDisponivelError,
    PermissaoNegadaError,
    RegistroJaExisteError,
    RegraDeNegocioError,
    SaldoInsuficienteError,
    UsuarioInativoError,
)
from rotas import apostas, auth, partidas, usuarios

app = FastAPI(
    title="Sistema de Apostas nos Jogos da Copa do Mundo 2026",
    description=(
        "API REST que expõe as histórias de usuário do desafio "
        "(HU1-HU10, HA1-HA5)."
    ),
    version="1.0.0",
)


@app.on_event("startup")
def _on_startup() -> None:
    init_db()


app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(partidas.router)
app.include_router(apostas.router)


# ---------------------------------------------------------------------
# Tradução das exceções de domínio (estrutura/servicos/exceptions.py)
# para respostas HTTP com o código de status adequado. Sem isso, toda
# violação de regra de negócio viraria um genérico 500.
# ---------------------------------------------------------------------

_STATUS_POR_EXCECAO = {
    RegistroJaExisteError: 409,       # conflito: CPF/e-mail/login já usado
    ApostaNaoEncontradaError: 404,
    SaldoInsuficienteError: 400,
    UsuarioInativoError: 403,
    PartidaNaoDisponivelError: 400,
    CredenciaisInvalidasError: 401,
    PermissaoNegadaError: 403,
}


@app.exception_handler(RegraDeNegocioError)
def handler_regra_de_negocio(request: Request, exc: RegraDeNegocioError) -> JSONResponse:
    codigo = _STATUS_POR_EXCECAO.get(type(exc), 400)
    return JSONResponse(status_code=codigo, content={"detail": str(exc)})


@app.exception_handler(ValueError)
def handler_value_error(request: Request, exc: ValueError) -> JSONResponse:
    # Os serviços usam ValueError tanto para "registro não encontrado"
    # quanto para validações simples (ex: pontos <= 0). Como não há um
    # tipo dedicado para "não encontrado", inferimos pelo texto da
    # mensagem — não é elegante, mas evita alterar a camada de serviço
    # só por causa da API.
    codigo = 404 if "não encontrad" in str(exc) else 400
    return JSONResponse(status_code=codigo, content={"detail": str(exc)})


@app.get("/", tags=["health"])
def raiz() -> dict:
    return {"status": "ok", "docs": "/docs"}


@app.exception_handler(IntegrityError)
def handler_integrity_error(request: Request, exc: IntegrityError) -> JSONResponse:
    # Ex: duas requisições simultâneas tentando criar o mesmo CPF/email/login
    # ao mesmo tempo — a checagem em UsuarioService.cadastrar não pega essa
    # corrida, mas a constraint UNIQUE do banco pega, e cai aqui.
    return JSONResponse(
        status_code=409,
        content={"detail": "Conflito de dados: um registro com esses valores já existe."},
    )


@app.exception_handler(SQLAlchemyError)
def handler_erro_de_banco(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    # Falha de conexão, timeout do banco, etc. Não expõe o erro interno
    # do driver/SQL pro cliente da API, só loga e devolve 503.
    return JSONResponse(
        status_code=503,
        content={"detail": "Banco de dados indisponível no momento. Tente novamente."},
    )
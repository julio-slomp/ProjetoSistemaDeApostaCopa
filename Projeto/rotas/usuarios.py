"""Rotas REST de Usuário — HU1, HU5, HU6, HU9, HU10, HA1, HA2."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from banco.database import get_db
from banco.models import Usuario
from estrutura.servicos.auth_service import AuthService
from estrutura.servicos.usuario_service import UsuarioService
from schemas.auth_schemas import LoginOut
from schemas.usuario_schemas import (
    ResetSenhaAdminIn,
    SaldoOut,
    TrocaSenhaIn,
    UsuarioCreate,
    UsuarioOut,
    UsuarioRankingOut,
)
from seguranca.admin_auth import verificar_admin
from seguranca.user_auth import usuario_logado

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


@router.post("", response_model=LoginOut, status_code=status.HTTP_201_CREATED)
def cadastrar_usuario(dados: UsuarioCreate, db: Session = Depends(get_db)):
    """
    HU1 - cria uma conta nova. Já devolve um token de sessão (auto-login),
    igual à maioria dos apps reais: você se cadastra e já entra logado,
    sem precisar chamar /auth/login em seguida.
    """
    usuario = UsuarioService(db).cadastrar(
        nome=dados.nome,
        email=dados.email,
        cpf=dados.cpf,
        dt_nascimento=dados.dt_nascimento,
        login=dados.login,
        senha=dados.senha,
    )
    token, _ = AuthService(db).login(dados.login, dados.senha)
    return LoginOut(token=token, usuario=usuario)


@router.get("/ranking", response_model=list[UsuarioRankingOut])
def ver_ranking(limite: int = 20, db: Session = Depends(get_db)):
    """HU10 - ranking de apostadores por acerto de palpites. Leitura pública."""
    return UsuarioService(db).ranking_por_acertos(limite)


@router.get("", response_model=list[UsuarioOut], dependencies=[Depends(verificar_admin)])
def listar_usuarios(db: Session = Depends(get_db)):
    """HA1 - relação de todos os usuários do sistema. Só admin."""
    return UsuarioService(db).listar_todos()


@router.get("/cpf/{cpf}", response_model=UsuarioOut, dependencies=[Depends(verificar_admin)])
def buscar_por_cpf(cpf: str, db: Session = Depends(get_db)):
    """HA2 - pesquisa de usuário pelo CPF. Só admin."""
    usuario = UsuarioService(db).buscar_por_cpf(cpf)
    if usuario is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuário não encontrado.")
    return usuario



@router.put(
    "/{usuario_id}/reset-senha",
    response_model=UsuarioOut,
    dependencies=[Depends(verificar_admin)],
)
def resetar_senha_usuario(
    usuario_id: int,
    dados: ResetSenhaAdminIn,
    db: Session = Depends(get_db),
):
    """HA - redefine a senha de um usuário sem exigir a senha atual.

    Use quando o usuário esqueceu a senha e não consegue mais acessar o sistema.
    Todas as sessões ativas do usuário são invalidadas após o reset,
    obrigando um novo login com a senha redefinida.
    """
    usuario = UsuarioService(db).reset_senha_admin(usuario_id, dados.nova_senha)
    return usuario

@router.get("/me", response_model=UsuarioOut)
def meus_dados(usuario: Usuario = Depends(usuario_logado)):
    """Dados do usuário logado (identificado pelo token, não por um ID na URL)."""
    return usuario


@router.get("/me/saldo", response_model=SaldoOut)
def meu_saldo(usuario: Usuario = Depends(usuario_logado)):
    """HU9 - saldo de pontos do usuário logado."""
    return SaldoOut(usuario_id=usuario.id, pontuacao=usuario.pontuacao)


@router.put("/me/senha", response_model=UsuarioOut)
def trocar_minha_senha(
    dados: TrocaSenhaIn,
    usuario: Usuario = Depends(usuario_logado),
    db: Session = Depends(get_db),
):
    """HU6 - troca de senha do usuário logado."""
    return UsuarioService(db).trocar_senha(usuario.id, dados.senha_atual, dados.nova_senha)


@router.post("/me/cancelar", response_model=UsuarioOut)
def cancelar_minha_participacao(
    usuario: Usuario = Depends(usuario_logado),
    db: Session = Depends(get_db),
):
    """HU5 - cancela a participação do usuário logado nas apostas (também derruba a sessão)."""
    return UsuarioService(db).cancelar_participacao(usuario.id)
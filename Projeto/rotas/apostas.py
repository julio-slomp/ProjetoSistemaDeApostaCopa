"""Rotas REST de Aposta — HU2, HU3, HU4, HA3, HA5."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from banco.database import get_db
from banco.models import Usuario
from estrutura.servicos.aposta_service import ApostaService
from schemas.aposta_schemas import ApostaCreate, ApostaOut, MultiplicarApostaIn
from schemas.partida_schemas import DetalhesOddsOut
from seguranca.admin_auth import verificar_admin
from seguranca.user_auth import usuario_logado

router = APIRouter(prefix="/apostas", tags=["apostas"])


@router.post("", response_model=ApostaOut, status_code=status.HTTP_201_CREATED)
def registrar_aposta(
    dados: ApostaCreate,
    usuario: Usuario = Depends(usuario_logado),
    db: Session = Depends(get_db),
):
    """HU2 - registra uma nova aposta em nome do usuário logado."""
    service = ApostaService(db)
    return service.registrar_aposta(
        usuario_id=usuario.id,
        partida_id=dados.partida_id,
        tipo_aposta=dados.tipo_aposta,
        pontos=dados.pontos,
    )


@router.get("/{aposta_id}/status", response_model=ApostaOut)
def status_da_aposta(
    aposta_id: int,
    usuario: Usuario = Depends(usuario_logado),
    db: Session = Depends(get_db),
):
    """HU3 - status da própria aposta, consultável a qualquer momento.

    Retorna os mesmos dados exibidos no registro da aposta (ApostaOut).
    """
    return ApostaService(db).status_da_aposta(aposta_id, usuario.id)


@router.put("/{aposta_id}/multiplicar", response_model=ApostaOut)
def multiplicar_aposta(
    aposta_id: int,
    dados: MultiplicarApostaIn,
    usuario: Usuario = Depends(usuario_logado),
    db: Session = Depends(get_db),
):
    """HU4 - aumenta o multiplicador de uma aposta própria já feita."""
    service = ApostaService(db)
    return service.multiplicar_aposta(aposta_id, dados.novo_multiplicador, usuario.id)


@router.get(
    "/partida/{partida_id}",
    response_model=list[ApostaOut],
    dependencies=[Depends(verificar_admin)],
)
def dados_de_apostas_da_partida(partida_id: int, db: Session = Depends(get_db)):
    """HA3 - apostas ativas de uma partida (lista individual). Só admin."""
    return ApostaService(db).dados_de_apostas_da_partida(partida_id)


@router.get(
    "/partida/{partida_id}/odds",
    response_model=DetalhesOddsOut,
    dependencies=[Depends(verificar_admin)],
)
def detalhes_odds_da_partida(partida_id: int, db: Session = Depends(get_db)):
    """HA5 - detalhe agregado: apostadores por time e odds resultantes. Só admin."""
    return ApostaService(db).detalhes_odds_da_partida(partida_id)
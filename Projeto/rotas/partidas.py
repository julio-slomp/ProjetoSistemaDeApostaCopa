"""Rotas REST de Partida/Seleção — HU7, HU8, HA4."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from banco.database import get_db
from estrutura.servicos.partida_service import PartidaService
from schemas.partida_schemas import FinalizarPartidaIn, PartidaCreate, PartidaOut
from seguranca.admin_auth import verificar_admin

router = APIRouter(prefix="/partidas", tags=["partidas"])


@router.post(
    "",
    response_model=PartidaOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verificar_admin)],
)
def criar_partida(dados: PartidaCreate, db: Session = Depends(get_db)):
    """HA4 - cria uma partida manualmente."""
    service = PartidaService(db)
    return service.criar_partida(
        nome_selecao1=dados.nome_selecao1,
        nome_selecao2=dados.nome_selecao2,
        data_hora=dados.data_hora,
        odd_vitoria1=dados.odd_vitoria1,
        odd_vitoria2=dados.odd_vitoria2,
        odd_empate=dados.odd_empate,
    )


@router.get("/ativas", response_model=list[PartidaOut])
def listar_apostas_ativas(db: Session = Depends(get_db)):
    """HU8 - partidas abertas para apostas, com as respectivas odds."""
    return PartidaService(db).apostas_ativas()


@router.get("/finalizadas", response_model=list[PartidaOut])
def listar_partidas_finalizadas(db: Session = Depends(get_db)):
    """Partidas já encerradas, com o resultado final de cada uma."""
    return PartidaService(db).partidas_finalizadas()


@router.post(
    "/sincronizar-copa",
    response_model=list[PartidaOut],
    dependencies=[Depends(verificar_admin)],
)
def sincronizar_copa(db: Session = Depends(get_db)):
    """
    HA4 - busca os jogos da Copa 2026 na football-data.org e cria as
    partidas novas. Requer FOOTBALL_DATA_API_KEY configurada no ambiente.
    """
    try:
        return PartidaService(db).sincronizar_copa_2026()
    except Exception as exc:  # erro de rede/credencial da API externa
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, f"Falha ao consultar a API externa: {exc}"
        ) from exc


@router.post(
    "/atualizar-resultados",
    response_model=list[PartidaOut],
    dependencies=[Depends(verificar_admin)],
)
def atualizar_resultados(db: Session = Depends(get_db)):
    """
    Consulta a football-data.org por partidas sincronizadas que já
    terminaram lá fora e finaliza-as no nosso sistema (paga as apostas).
    """
    try:
        return PartidaService(db).atualizar_resultados()
    except Exception as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, f"Falha ao consultar a API externa: {exc}"
        ) from exc


@router.post(
    "/{partida_id}/finalizar",
    response_model=PartidaOut,
    dependencies=[Depends(verificar_admin)],
)
def finalizar_partida(partida_id: int, dados: FinalizarPartidaIn, db: Session = Depends(get_db)):
    """Define o resultado final manualmente e paga/devolve as apostas."""
    return PartidaService(db).finalizar_partida(partida_id, dados.resultado)


@router.get("/selecoes/{selecao_id}/historico", response_model=list[PartidaOut])
def historico_da_selecao(selecao_id: int, db: Session = Depends(get_db)):
    """HU7 - jogos já finalizados de uma seleção nesta copa."""
    return PartidaService(db).historico_da_selecao(selecao_id)
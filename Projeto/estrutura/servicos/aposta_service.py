"""
Camada de serviço para Aposta.

Cobre: HU2 (registrar aposta), HU3 (ver status), HU4 (multiplicar aposta),
HA3/HA5 (dados de apostas de uma partida), e a resolução das apostas
quando uma partida termina.
"""

from sqlalchemy.orm import Session

from banco.enums import ResultadoPartida, StatusAposta, StatusPartida, TipoAposta
from banco.models import Aposta, Partida, Usuario
from estrutura.repositorios.aposta_repository import ApostaRepository
from estrutura.repositorios.partida_repository import PartidaRepository
from estrutura.repositorios.usuario_repository import UsuarioRepository
from estrutura.servicos.exceptions import (
    ApostaNaoEncontradaError,
    PartidaNaoDisponivelError,
    PermissaoNegadaError,
    SaldoInsuficienteError,
    UsuarioInativoError,
)

MULTIPLICADOR_INICIAL = 1


class ApostaService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ApostaRepository(db)
        self.usuario_repo = UsuarioRepository(db)
        self.partida_repo = PartidaRepository(db)

    def _garantir_usuario_ativo(self, usuario: Usuario) -> None:
        if not usuario.ativo:
            raise UsuarioInativoError("Usuário cancelou a participação nas apostas.")

    def _odd_para_tipo(self, partida: Partida, tipo: TipoAposta) -> float:
        return {
            TipoAposta.VITORIA_SELECAO_1: partida.odd_vitoria1,
            TipoAposta.VITORIA_SELECAO_2: partida.odd_vitoria2,
        }[tipo]

    def registrar_aposta(
        self, usuario_id: int, partida_id: int, tipo_aposta: TipoAposta, pontos: int
    ) -> Aposta:
        """
        HU2 - registra uma aposta nova.

        Regra: o usuário não "muda" uma aposta existente — cada chamada
        cria um registro novo e independente (ele pode inclusive ter
        várias apostas ativas na mesma partida, cada uma com seu próprio
        palpite e pontos). Os pontos apostados são debitados do saldo
        imediatamente, o que garante a regra "é necessário ter uma
        quantidade suficiente de pontos" mesmo com várias apostas abertas
        ao mesmo tempo.
        """
        usuario = self.usuario_repo.get(usuario_id)
        if usuario is None:
            raise ValueError("Usuário não encontrado.")
        self._garantir_usuario_ativo(usuario)

        partida = self.partida_repo.get(partida_id)
        if partida is None:
            raise ValueError("Partida não encontrada.")
        if partida.status != StatusPartida.AGENDADA:
            raise PartidaNaoDisponivelError("Partida já começou ou terminou.")

        if pontos <= 0:
            raise ValueError("A quantidade de pontos apostados deve ser positiva.")
        if usuario.pontuacao < pontos:
            raise SaldoInsuficienteError("Pontos insuficientes para essa aposta.")

        usuario.pontuacao -= pontos
        odd_momento = self._odd_para_tipo(partida, tipo_aposta)

        aposta = Aposta(
            id_usuario=usuario_id,
            id_partida=partida_id,
            tipo_aposta=tipo_aposta,
            pontos_apostados=pontos,
            odd_momento=odd_momento,
            multiplicador=MULTIPLICADOR_INICIAL,
            status=StatusAposta.PENDENTE,
            ativa=True,
        )
        self.repo.add(aposta)
        self.repo.commit()
        self._recalcular_odds(partida)
        return aposta

    def multiplicar_aposta(self, aposta_id: int, novo_multiplicador: int, usuario_id: int) -> Aposta:
        """
        HU4 - aumenta o multiplicador de uma aposta já feita (x2, x3, x4, x5...).

        Exemplo: apostou 1000 pontos e escolhe multiplicar por 3 -> se
        ganhar, recebe 1000 * 3 * odd; se perder, perde os 3000 pontos
        (1000 * 3) que ficaram em risco. Só é permitido multiplicar se o
        usuário tiver saldo suficiente para cobrir o valor adicional em
        risco (a diferença entre o total novo e o que já estava reservado
        pela aposta original).

        `usuario_id` vem do token de sessão de quem está chamando — só o
        dono da aposta pode multiplicá-la.
        """
        aposta = self.repo.get(aposta_id)
        if aposta is None or not aposta.ativa:
            raise ApostaNaoEncontradaError("Não existe aposta ativa para multiplicar.")
        if aposta.id_usuario != usuario_id:
            raise PermissaoNegadaError("Essa aposta não pertence a este usuário.")
        if novo_multiplicador <= aposta.multiplicador:
            raise ValueError("O novo multiplicador deve ser maior que o atual.")

        usuario = self.usuario_repo.get(aposta.id_usuario)
        total_ja_reservado = aposta.pontos_apostados * aposta.multiplicador
        total_desejado = aposta.pontos_apostados * novo_multiplicador
        custo_adicional = total_desejado - total_ja_reservado

        if usuario.pontuacao < custo_adicional:
            raise SaldoInsuficienteError(
                "Pontos insuficientes para multiplicar a aposta: é necessário "
                f"ter {custo_adicional} pontos em caixa."
            )

        usuario.pontuacao -= custo_adicional
        aposta.multiplicador = novo_multiplicador
        self.repo.commit()
        return aposta

    def status_da_aposta(self, aposta_id: int, usuario_id: int) -> Aposta:
        """
        HU3 - status atual da aposta (pode ser consultado a qualquer momento).
        `usuario_id` vem do token — só o dono vê o status da própria aposta.

        Devolve a Aposta inteira (não só o enum de status) para a rota
        conseguir montar uma resposta detalhada.
        """
        aposta = self.repo.get(aposta_id)
        if aposta is None:
            raise ApostaNaoEncontradaError("Aposta não encontrada.")
        if aposta.id_usuario != usuario_id:
            raise PermissaoNegadaError("Essa aposta não pertence a este usuário.")
        return aposta

    def dados_de_apostas_da_partida(self, partida_id: int) -> list[Aposta]:
        """HA3 - lista as apostas ativas de uma partida (dado individual)."""
        return self.repo.get_apostas_ativas_da_partida(partida_id)

    def detalhes_odds_da_partida(self, partida_id: int) -> dict:
        """
        HA5 - detalhe agregado de uma partida: quantos apostadores há em
        cada time e as odds resultantes da fórmula do desafio. Reaproveita
        a mesma contagem usada em _recalcular_odds, só que devolvendo o
        total em vez de só aplicar a fórmula internamente.
        """
        partida = self.partida_repo.get(partida_id)
        if partida is None:
            raise ValueError("Partida não encontrada.")

        apostas_ativas = self.repo.get_apostas_ativas_da_partida(partida_id)
        contagem = {TipoAposta.VITORIA_SELECAO_1: 0, TipoAposta.VITORIA_SELECAO_2: 0}
        for aposta in apostas_ativas:
            contagem[aposta.tipo_aposta] += 1

        apostadores_1 = contagem[TipoAposta.VITORIA_SELECAO_1]
        apostadores_2 = contagem[TipoAposta.VITORIA_SELECAO_2]

        return {
            "partida_id": partida.id,
            "selecao1": partida.selecao1,
            "selecao2": partida.selecao2,
            "apostadores_selecao1": apostadores_1,
            "apostadores_selecao2": apostadores_2,
            "total_apostadores": apostadores_1 + apostadores_2,
            "odd_vitoria1": partida.odd_vitoria1,
            "odd_vitoria2": partida.odd_vitoria2,
            "odd_empate": partida.odd_empate,
        }

    def resolver_apostas(self, apostas: list[Aposta], resultado: ResultadoPartida) -> None:
        """
        Paga/recusa/devolve as apostas de uma partida finalizada.

        - Empate: devolve o valor em risco (pontos_apostados * multiplicador)
          para todo mundo, não importa em qual time a pessoa apostou, e o
          ranking de acertos não muda — regra explícita do desafio ("se
          empatar devolve as apostas e o ranking de palpites fica como
          está"). Não existe opção de apostar em empate, então esse é o
          único jeito de uma partida empatada afetar as apostas.
        - Vitória de um time: quem apostou nesse time recebe
          pontos_apostados * multiplicador * odd_momento e ganha um acerto
          no contador de ranking; quem apostou no outro time já teve os
          pontos debitados no momento da aposta, então nada mais acontece
          com o saldo dele.
        """
        for aposta in apostas:
            usuario = self.usuario_repo.get(aposta.id_usuario)
            total_em_risco = aposta.pontos_apostados * aposta.multiplicador

            if resultado == ResultadoPartida.EMPATE:
                usuario.pontuacao += total_em_risco
                aposta.status = StatusAposta.DEVOLVIDA
            elif aposta.tipo_aposta.value == resultado.value:
                usuario.pontuacao += round(total_em_risco * aposta.odd_momento)
                usuario.acertos += 1
                aposta.status = StatusAposta.GANHOU
            else:
                aposta.status = StatusAposta.PERDEU

            aposta.ativa = False

            # Regra: se os pontos do usuário chegarem a zero, ele fica
            # inativo (não pode mais apostar) em vez de ser excluído —
            # preserva o histórico de apostas e o registro do usuário.
            if usuario.pontuacao <= 0:
                usuario.ativo = False

        self.db.commit()

    def _recalcular_odds(self, partida: Partida) -> None:
        """
        Recalcula as odds de vitória da partida com base no número de
        apostadores em cada time, seguindo a fórmula do quadro branco do
        desafio:
            nova_odd_time_X = 1 + (apostadores_do_outro_time / apostadores_do_time_X)

        Como não existe aposta em empate, odd_empate não é recalculada
        aqui — permanece com o valor definido na criação da partida.
        """
        apostas_ativas = self.repo.get_apostas_ativas_da_partida(partida.id)

        contagem = {TipoAposta.VITORIA_SELECAO_1: 0, TipoAposta.VITORIA_SELECAO_2: 0}
        for aposta in apostas_ativas:
            contagem[aposta.tipo_aposta] += 1

        total = sum(contagem.values())
        if total == 0:
            return  # ninguém apostou ainda, mantém as odds iniciais

        def nova_odd(tipo: TipoAposta, odd_atual: float) -> float:
            proprio = contagem[tipo]
            if proprio == 0:
                return odd_atual  # sem apostadores desse lado, mantém a odd
            outros = total - proprio
            return round(1 + (outros / proprio), 2)

        partida.odd_vitoria1 = nova_odd(TipoAposta.VITORIA_SELECAO_1, partida.odd_vitoria1)
        partida.odd_vitoria2 = nova_odd(TipoAposta.VITORIA_SELECAO_2, partida.odd_vitoria2)

        self.db.commit()
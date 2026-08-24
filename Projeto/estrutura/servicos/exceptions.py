"""Exceções de regras de negócio do domínio de apostas."""


class RegraDeNegocioError(Exception):
    """Classe base para violações de regras de negócio."""


class IdadeMinimaError(RegraDeNegocioError):
    """Usuário não tem 18 anos ou mais (HU1)."""


class SenhaInvalidaError(RegraDeNegocioError):
    """Senha não atende aos critérios exigidos (HU1/HU6)."""


class SaldoInsuficienteError(RegraDeNegocioError):
    """Usuário não tem pontos suficientes para a operação (HU2/HU4)."""


class UsuarioInativoError(RegraDeNegocioError):
    """Usuário cancelou a participação e não pode mais operar (HU5)."""


class ApostaNaoEncontradaError(RegraDeNegocioError):
    """Não existe aposta ativa para multiplicar/consultar (HU3/HU4)."""


class PartidaNaoDisponivelError(RegraDeNegocioError):
    """Partida já começou/terminou e não aceita mais apostas."""


class RegistroJaExisteError(RegraDeNegocioError):
    """CPF, email ou login já cadastrados (HU1)."""


class CredenciaisInvalidasError(RegraDeNegocioError):
    """Login ou senha incorretos, ou tentativa de logar com conta inativa."""


class PermissaoNegadaError(RegraDeNegocioError):
    """Usuário logado tentou agir sobre um recurso que não é dele (ex: aposta de outra pessoa)."""

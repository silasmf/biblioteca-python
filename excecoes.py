"""Exceções de domínio do sistema de biblioteca.

Todas herdam de BibliotecaError, assim o menu captura um único tipo
e exibe a mensagem sem encerrar o programa.
"""


class BibliotecaError(Exception):
    """Base para todos os erros de regra de negócio."""


class DadosInvalidosError(BibliotecaError):
    """Campo vazio, ano inválido, quantidade negativa etc."""


class LivroNaoEncontradoError(BibliotecaError):
    """ID de livro inexistente."""


class UsuarioNaoEncontradoError(BibliotecaError):
    """ID de usuário inexistente."""


class LivroIndisponivelError(BibliotecaError):
    """Livro sem cópias disponíveis para empréstimo."""


class EmprestimoDuplicadoError(BibliotecaError):
    """Usuário já possui uma cópia deste livro em aberto."""


class EmprestimoNaoEncontradoError(BibliotecaError):
    """Devolução de um livro que não está emprestado ao usuário."""


class RegistroDuplicadoError(BibliotecaError):
    """Livro já cadastrado com mesmo título, autor e ano."""

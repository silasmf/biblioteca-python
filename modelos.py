"""Entidades do domínio: Livro, Usuario e Emprestimo.

Cada classe valida seus próprios dados na criação, então nenhum
objeto inválido chega ao banco.
"""

from dataclasses import dataclass
from datetime import date
from typing import Optional

from excecoes import DadosInvalidosError


def _texto_obrigatorio(valor: str, campo: str) -> str:
    """Remove espaços extras e rejeita texto vazio."""
    valor = (valor or "").strip()
    if not valor:
        raise DadosInvalidosError(f"O campo '{campo}' é obrigatório.")
    return valor


@dataclass
class Livro:
    titulo: str
    autor: str
    ano: int
    total_copias: int
    copias_disponiveis: Optional[int] = None  # None = igual ao total (livro novo)
    id: Optional[int] = None                  # gerado pelo banco

    def __post_init__(self):
        self.titulo = _texto_obrigatorio(self.titulo, "título")
        self.autor = _texto_obrigatorio(self.autor, "autor")

        ano_atual = date.today().year
        if not 1 <= self.ano <= ano_atual:
            raise DadosInvalidosError(f"Ano deve estar entre 1 e {ano_atual}.")

        if self.total_copias < 1:
            raise DadosInvalidosError("O livro deve ter pelo menos 1 cópia.")

        if self.copias_disponiveis is None:
            self.copias_disponiveis = self.total_copias
        if not 0 <= self.copias_disponiveis <= self.total_copias:
            raise DadosInvalidosError("Cópias disponíveis fora do intervalo válido.")

    def __str__(self):
        return (f"[{self.id}] {self.titulo} - {self.autor} ({self.ano}) | "
                f"disponíveis: {self.copias_disponiveis}/{self.total_copias}")


@dataclass
class Usuario:
    nome: str
    contato: str
    id: Optional[int] = None  # número de identificação gerado pelo banco

    def __post_init__(self):
        self.nome = _texto_obrigatorio(self.nome, "nome")
        self.contato = _texto_obrigatorio(self.contato, "contato")

    def __str__(self):
        return f"[{self.id}] {self.nome} | contato: {self.contato}"


@dataclass
class Emprestimo:
    livro_id: int
    usuario_id: int
    data_emprestimo: str                  # ISO: AAAA-MM-DD
    data_devolucao: Optional[str] = None  # None = empréstimo em aberto
    id: Optional[int] = None

    @property
    def em_aberto(self) -> bool:
        return self.data_devolucao is None

"""Regras de negócio da biblioteca.

Valida as operações e lança exceções de domínio. Não lê teclado nem
imprime nada: isso é papel do menu (main.py), o que permite testar
as regras diretamente.
"""

import sqlite3
from datetime import date
from typing import List

from excecoes import (EmprestimoDuplicadoError, EmprestimoNaoEncontradoError,
                      LivroIndisponivelError, LivroNaoEncontradoError,
                      RegistroDuplicadoError, UsuarioNaoEncontradoError)
from modelos import Emprestimo, Livro, Usuario
from repositorio import Repositorio


class Biblioteca:
    def __init__(self, repositorio: Repositorio):
        self.repo = repositorio

    # ---------- Cadastros ----------

    def cadastrar_livro(self, titulo: str, autor: str, ano: int, copias: int) -> Livro:
        livro = Livro(titulo, autor, ano, copias)  # validação acontece aqui
        try:
            return self.repo.inserir_livro(livro)
        except sqlite3.IntegrityError:
            raise RegistroDuplicadoError(
                f"'{livro.titulo}' de {livro.autor} ({livro.ano}) já está cadastrado.")

    def cadastrar_usuario(self, nome: str, contato: str) -> Usuario:
        return self.repo.inserir_usuario(Usuario(nome, contato))

    # ---------- Empréstimo e devolução ----------

    def emprestar(self, livro_id: int, usuario_id: int) -> Emprestimo:
        livro = self._obter_livro(livro_id)
        self._obter_usuario(usuario_id)

        if self.repo.buscar_emprestimo_aberto(livro_id, usuario_id):
            raise EmprestimoDuplicadoError("Este usuário já está com uma cópia deste livro.")
        if livro.copias_disponiveis == 0:
            raise LivroIndisponivelError(f"'{livro.titulo}' não tem cópias disponíveis.")

        emprestimo = Emprestimo(livro_id, usuario_id, date.today().isoformat())
        # Segunda checagem dentro da transação, caso o estoque mude entre a leitura e a gravação
        if not self.repo.registrar_emprestimo(emprestimo):
            raise LivroIndisponivelError(f"'{livro.titulo}' não tem cópias disponíveis.")
        return emprestimo

    def devolver(self, livro_id: int, usuario_id: int) -> Emprestimo:
        self._obter_livro(livro_id)
        self._obter_usuario(usuario_id)

        emprestimo = self.repo.buscar_emprestimo_aberto(livro_id, usuario_id)
        if emprestimo is None:
            raise EmprestimoNaoEncontradoError(
                "Não há empréstimo em aberto deste livro para este usuário.")

        self.repo.registrar_devolucao(emprestimo, date.today().isoformat())
        return emprestimo

    # ---------- Consulta e relatórios ----------

    def consultar(self, titulo: str = None, autor: str = None, ano: int = None) -> List[Livro]:
        return self.repo.consultar_livros(titulo, autor, ano)

    def relatorio_disponiveis(self) -> List[Livro]:
        return self.repo.listar_livros_disponiveis()

    def relatorio_emprestados(self):
        return self.repo.listar_emprestimos_abertos()

    def relatorio_usuarios(self) -> List[Usuario]:
        return self.repo.listar_usuarios()

    # ---------- Auxiliares ----------

    def _obter_livro(self, livro_id: int) -> Livro:
        livro = self.repo.buscar_livro(livro_id)
        if livro is None:
            raise LivroNaoEncontradoError(f"Livro com ID {livro_id} não encontrado.")
        return livro

    def _obter_usuario(self, usuario_id: int) -> Usuario:
        usuario = self.repo.buscar_usuario(usuario_id)
        if usuario is None:
            raise UsuarioNaoEncontradoError(f"Usuário com ID {usuario_id} não encontrado.")
        return usuario

"""Camada de persistência em SQLite.

Única parte do sistema que conhece SQL. Converte linhas do banco em
objetos do domínio e vice-versa.
"""

import sqlite3
from typing import List, Optional

from modelos import Emprestimo, Livro, Usuario

ESQUEMA = """
CREATE TABLE IF NOT EXISTS livros (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo             TEXT    NOT NULL,
    autor              TEXT    NOT NULL,
    ano                INTEGER NOT NULL,
    total_copias       INTEGER NOT NULL CHECK (total_copias >= 1),
    copias_disponiveis INTEGER NOT NULL
        CHECK (copias_disponiveis BETWEEN 0 AND total_copias),
    UNIQUE (titulo, autor, ano)
);

CREATE TABLE IF NOT EXISTS usuarios (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    nome    TEXT NOT NULL,
    contato TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS emprestimos (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    livro_id        INTEGER NOT NULL REFERENCES livros(id),
    usuario_id      INTEGER NOT NULL REFERENCES usuarios(id),
    data_emprestimo TEXT    NOT NULL,
    data_devolucao  TEXT               -- NULL = empréstimo em aberto
);

-- Regra no banco: um usuário não pode ter duas cópias do mesmo livro em aberto
CREATE UNIQUE INDEX IF NOT EXISTS ux_emprestimo_aberto
    ON emprestimos (livro_id, usuario_id)
    WHERE data_devolucao IS NULL;
"""


class Repositorio:
    def __init__(self, caminho: str = "biblioteca.db"):
        # ":memory:" cria um banco temporário (usado nos testes)
        self.conn = sqlite3.connect(caminho)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")  # SQLite não valida FK por padrão
        self.conn.executescript(ESQUEMA)

    def fechar(self):
        self.conn.close()

    # ---------- Livros ----------

    def inserir_livro(self, livro: Livro) -> Livro:
        with self.conn:  # commit automático; rollback em caso de erro
            cur = self.conn.execute(
                "INSERT INTO livros (titulo, autor, ano, total_copias, copias_disponiveis) "
                "VALUES (?, ?, ?, ?, ?)",
                (livro.titulo, livro.autor, livro.ano,
                 livro.total_copias, livro.copias_disponiveis),
            )
        livro.id = cur.lastrowid
        return livro

    def buscar_livro(self, livro_id: int) -> Optional[Livro]:
        row = self.conn.execute("SELECT * FROM livros WHERE id = ?", (livro_id,)).fetchone()
        return Livro(**dict(row)) if row else None

    def consultar_livros(self, titulo: str = None, autor: str = None,
                         ano: int = None) -> List[Livro]:
        """Filtros opcionais e combináveis; título e autor por trecho, sem diferenciar maiúsculas."""
        sql, params = "SELECT * FROM livros WHERE 1 = 1", []
        if titulo:
            sql += " AND titulo LIKE ?"
            params.append(f"%{titulo}%")
        if autor:
            sql += " AND autor LIKE ?"
            params.append(f"%{autor}%")
        if ano is not None:
            sql += " AND ano = ?"
            params.append(ano)
        sql += " ORDER BY titulo"
        return [Livro(**dict(r)) for r in self.conn.execute(sql, params)]

    def listar_livros_disponiveis(self) -> List[Livro]:
        rows = self.conn.execute(
            "SELECT * FROM livros WHERE copias_disponiveis > 0 ORDER BY titulo")
        return [Livro(**dict(r)) for r in rows]

    # ---------- Usuários ----------

    def inserir_usuario(self, usuario: Usuario) -> Usuario:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO usuarios (nome, contato) VALUES (?, ?)",
                (usuario.nome, usuario.contato),
            )
        usuario.id = cur.lastrowid
        return usuario

    def buscar_usuario(self, usuario_id: int) -> Optional[Usuario]:
        row = self.conn.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        return Usuario(**dict(row)) if row else None

    def listar_usuarios(self) -> List[Usuario]:
        return [Usuario(**dict(r)) for r in
                self.conn.execute("SELECT * FROM usuarios ORDER BY nome")]

    # ---------- Empréstimos ----------

    def buscar_emprestimo_aberto(self, livro_id: int, usuario_id: int) -> Optional[Emprestimo]:
        row = self.conn.execute(
            "SELECT * FROM emprestimos "
            "WHERE livro_id = ? AND usuario_id = ? AND data_devolucao IS NULL",
            (livro_id, usuario_id),
        ).fetchone()
        return Emprestimo(**dict(row)) if row else None

    def registrar_emprestimo(self, emprestimo: Emprestimo) -> bool:
        """Baixa o estoque e grava o empréstimo na mesma transação.

        Retorna False se não havia cópia disponível (nada é gravado).
        """
        with self.conn:  # commit ao final; rollback em caso de erro
            cur = self.conn.execute(
                "UPDATE livros SET copias_disponiveis = copias_disponiveis - 1 "
                "WHERE id = ? AND copias_disponiveis > 0",
                (emprestimo.livro_id,),
            )
            if cur.rowcount == 0:
                return False  # sem estoque: nada é gravado
            cur = self.conn.execute(
                "INSERT INTO emprestimos (livro_id, usuario_id, data_emprestimo) "
                "VALUES (?, ?, ?)",
                (emprestimo.livro_id, emprestimo.usuario_id,
                 emprestimo.data_emprestimo),
            )
        emprestimo.id = cur.lastrowid
        return True

    def registrar_devolucao(self, emprestimo: Emprestimo, data_devolucao: str):
        """Fecha o empréstimo e devolve a cópia ao estoque na mesma transação."""
        with self.conn:
            self.conn.execute(
                "UPDATE emprestimos SET data_devolucao = ? WHERE id = ?",
                (data_devolucao, emprestimo.id),
            )
            self.conn.execute(
                "UPDATE livros SET copias_disponiveis = copias_disponiveis + 1 WHERE id = ?",
                (emprestimo.livro_id,),
            )
        emprestimo.data_devolucao = data_devolucao

    def listar_emprestimos_abertos(self) -> List[sqlite3.Row]:
        """Relatório de livros emprestados: quem pegou o quê e quando."""
        return self.conn.execute(
            """
            SELECT e.id   AS emprestimo_id,
                   l.id   AS livro_id,
                   l.titulo,
                   u.id   AS usuario_id,
                   u.nome AS usuario,
                   e.data_emprestimo
              FROM emprestimos e
              JOIN livros   l ON l.id = e.livro_id
              JOIN usuarios u ON u.id = e.usuario_id
             WHERE e.data_devolucao IS NULL
             ORDER BY e.data_emprestimo, l.titulo
            """
        ).fetchall()

"""Testes automatizados do sistema de biblioteca.

Cada teste usa um banco em memória novo, então os testes são
independentes entre si. Executar: python -m unittest -v
"""

import os
import tempfile
import unittest

from biblioteca import Biblioteca
from excecoes import (DadosInvalidosError, EmprestimoDuplicadoError,
                      EmprestimoNaoEncontradoError, LivroIndisponivelError,
                      LivroNaoEncontradoError, RegistroDuplicadoError,
                      UsuarioNaoEncontradoError)
from repositorio import Repositorio


class BaseTeste(unittest.TestCase):
    def setUp(self):
        self.repo = Repositorio(":memory:")
        self.bib = Biblioteca(self.repo)
        self.livro = self.bib.cadastrar_livro("Dom Casmurro", "Machado de Assis", 1899, 2)
        self.ana = self.bib.cadastrar_usuario("Ana", "ana@email.com")
        self.bruno = self.bib.cadastrar_usuario("Bruno", "11 99999-0000")

    def tearDown(self):
        self.repo.fechar()


class TestCadastro(BaseTeste):
    def test_cadastra_livro_com_estoque_cheio(self):
        self.assertIsNotNone(self.livro.id)
        self.assertEqual(self.livro.copias_disponiveis, 2)

    def test_cadastra_usuario_com_id_gerado(self):
        self.assertNotEqual(self.ana.id, self.bruno.id)

    def test_rejeita_titulo_vazio(self):
        with self.assertRaises(DadosInvalidosError):
            self.bib.cadastrar_livro("   ", "Autor", 2000, 1)

    def test_rejeita_ano_futuro(self):
        with self.assertRaises(DadosInvalidosError):
            self.bib.cadastrar_livro("Livro", "Autor", 3000, 1)

    def test_rejeita_zero_copias(self):
        with self.assertRaises(DadosInvalidosError):
            self.bib.cadastrar_livro("Livro", "Autor", 2000, 0)

    def test_rejeita_livro_duplicado(self):
        with self.assertRaises(RegistroDuplicadoError):
            self.bib.cadastrar_livro("Dom Casmurro", "Machado de Assis", 1899, 1)

    def test_rejeita_usuario_sem_contato(self):
        with self.assertRaises(DadosInvalidosError):
            self.bib.cadastrar_usuario("Carlos", "")


class TestEmprestimo(BaseTeste):
    def test_emprestimo_reduz_estoque(self):
        self.bib.emprestar(self.livro.id, self.ana.id)
        self.assertEqual(self.repo.buscar_livro(self.livro.id).copias_disponiveis, 1)

    def test_bloqueia_sem_estoque(self):
        self.bib.emprestar(self.livro.id, self.ana.id)
        self.bib.emprestar(self.livro.id, self.bruno.id)
        carlos = self.bib.cadastrar_usuario("Carlos", "carlos@email.com")
        with self.assertRaises(LivroIndisponivelError):
            self.bib.emprestar(self.livro.id, carlos.id)
        # estoque não pode ficar negativo
        self.assertEqual(self.repo.buscar_livro(self.livro.id).copias_disponiveis, 0)

    def test_bloqueia_mesmo_livro_duas_vezes_para_mesmo_usuario(self):
        self.bib.emprestar(self.livro.id, self.ana.id)
        with self.assertRaises(EmprestimoDuplicadoError):
            self.bib.emprestar(self.livro.id, self.ana.id)

    def test_livro_inexistente(self):
        with self.assertRaises(LivroNaoEncontradoError):
            self.bib.emprestar(999, self.ana.id)

    def test_usuario_inexistente(self):
        with self.assertRaises(UsuarioNaoEncontradoError):
            self.bib.emprestar(self.livro.id, 999)


class TestDevolucao(BaseTeste):
    def test_devolucao_restaura_estoque(self):
        self.bib.emprestar(self.livro.id, self.ana.id)
        self.bib.devolver(self.livro.id, self.ana.id)
        self.assertEqual(self.repo.buscar_livro(self.livro.id).copias_disponiveis, 2)

    def test_rejeita_devolucao_sem_emprestimo(self):
        with self.assertRaises(EmprestimoNaoEncontradoError):
            self.bib.devolver(self.livro.id, self.ana.id)

    def test_rejeita_devolucao_dupla(self):
        self.bib.emprestar(self.livro.id, self.ana.id)
        self.bib.devolver(self.livro.id, self.ana.id)
        with self.assertRaises(EmprestimoNaoEncontradoError):
            self.bib.devolver(self.livro.id, self.ana.id)

    def test_pode_emprestar_de_novo_apos_devolver(self):
        self.bib.emprestar(self.livro.id, self.ana.id)
        self.bib.devolver(self.livro.id, self.ana.id)
        self.bib.emprestar(self.livro.id, self.ana.id)  # não deve lançar erro


class TestConsultaERelatorios(BaseTeste):
    def setUp(self):
        super().setUp()
        self.bib.cadastrar_livro("Memórias Póstumas de Brás Cubas", "Machado de Assis", 1881, 1)
        self.bib.cadastrar_livro("O Cortiço", "Aluísio Azevedo", 1890, 1)

    def test_consulta_por_autor(self):
        self.assertEqual(len(self.bib.consultar(autor="machado")), 2)

    def test_consulta_por_titulo_parcial(self):
        self.assertEqual(self.bib.consultar(titulo="cortiço")[0].autor, "Aluísio Azevedo")

    def test_consulta_por_ano(self):
        self.assertEqual(len(self.bib.consultar(ano=1899)), 1)

    def test_consulta_sem_resultado(self):
        self.assertEqual(self.bib.consultar(titulo="inexistente"), [])

    def test_relatorios(self):
        cortico = self.bib.consultar(titulo="Cortiço")[0]
        self.bib.emprestar(cortico.id, self.ana.id)

        disponiveis = [l.titulo for l in self.bib.relatorio_disponiveis()]
        self.assertNotIn("O Cortiço", disponiveis)  # única cópia emprestada

        emprestados = self.bib.relatorio_emprestados()
        self.assertEqual(len(emprestados), 1)
        self.assertEqual(emprestados[0]["usuario"], "Ana")

        self.assertEqual(len(self.bib.relatorio_usuarios()), 2)


class TestPersistencia(unittest.TestCase):
    def test_dados_sobrevivem_ao_fechar_o_programa(self):
        caminho = os.path.join(tempfile.mkdtemp(), "teste.db")

        repo = Repositorio(caminho)
        bib = Biblioteca(repo)
        livro = bib.cadastrar_livro("Livro", "Autor", 2000, 1)
        usuario = bib.cadastrar_usuario("Ana", "ana@email.com")
        bib.emprestar(livro.id, usuario.id)
        repo.fechar()

        # "reabre o programa"
        repo = Repositorio(caminho)
        self.assertEqual(repo.buscar_livro(livro.id).copias_disponiveis, 0)
        self.assertEqual(len(repo.listar_emprestimos_abertos()), 1)
        repo.fechar()


if __name__ == "__main__":
    unittest.main()

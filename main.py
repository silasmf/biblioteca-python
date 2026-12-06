"""Interface de console do sistema de biblioteca.

Responsável só por ler a entrada, chamar a Biblioteca e exibir o
resultado. Erros de regra de negócio são exibidos sem encerrar o programa.
"""

from biblioteca import Biblioteca
from excecoes import BibliotecaError
from repositorio import Repositorio

MENU = """
========== BIBLIOTECA ==========
 1. Cadastrar livro
 2. Cadastrar usuário
 3. Emprestar livro
 4. Devolver livro
 5. Consultar livros
 6. Relatório: livros disponíveis
 7. Relatório: livros emprestados
 8. Relatório: usuários cadastrados
 0. Sair
================================"""


def ler_inteiro(mensagem: str, opcional: bool = False):
    """Repete a pergunta até receber um número inteiro (ou vazio, se opcional)."""
    while True:
        valor = input(mensagem).strip()
        if opcional and valor == "":
            return None
        try:
            return int(valor)
        except ValueError:
            print("  Valor inválido: digite um número inteiro.")


def exibir_lista(itens, vazio: str):
    if not itens:
        print(f"  {vazio}")
    for item in itens:
        print(f"  {item}")


def cadastrar_livro(bib: Biblioteca):
    livro = bib.cadastrar_livro(
        input("Título: "), input("Autor: "),
        ler_inteiro("Ano de publicação: "), ler_inteiro("Número de cópias: "))
    print(f"  Livro cadastrado: {livro}")


def cadastrar_usuario(bib: Biblioteca):
    usuario = bib.cadastrar_usuario(input("Nome: "), input("Contato (e-mail ou telefone): "))
    print(f"  Usuário cadastrado com o número de identificação {usuario.id}.")


def emprestar(bib: Biblioteca):
    emp = bib.emprestar(ler_inteiro("ID do livro: "), ler_inteiro("ID do usuário: "))
    print(f"  Empréstimo {emp.id} registrado em {emp.data_emprestimo}.")


def devolver(bib: Biblioteca):
    bib.devolver(ler_inteiro("ID do livro: "), ler_inteiro("ID do usuário: "))
    print("  Devolução registrada.")


def consultar(bib: Biblioteca):
    print("Preencha um ou mais filtros (Enter para ignorar):")
    titulo = input("  Título: ").strip() or None
    autor = input("  Autor: ").strip() or None
    ano = ler_inteiro("  Ano: ", opcional=True)
    exibir_lista(bib.consultar(titulo, autor, ano), "Nenhum livro encontrado.")


def relatorio_emprestados(bib: Biblioteca):
    linhas = bib.relatorio_emprestados()
    if not linhas:
        print("  Nenhum livro emprestado no momento.")
    for r in linhas:
        print(f"  [{r['livro_id']}] {r['titulo']} -> [{r['usuario_id']}] {r['usuario']} "
              f"desde {r['data_emprestimo']}")


# Mapa opção -> ação (evita uma cadeia longa de if/elif)
ACOES = {
    "1": cadastrar_livro,
    "2": cadastrar_usuario,
    "3": emprestar,
    "4": devolver,
    "5": consultar,
    "6": lambda b: exibir_lista(b.relatorio_disponiveis(), "Nenhum livro disponível."),
    "7": relatorio_emprestados,
    "8": lambda b: exibir_lista(b.relatorio_usuarios(), "Nenhum usuário cadastrado."),
}


def main():
    repo = Repositorio("biblioteca.db")
    bib = Biblioteca(repo)
    try:
        while True:
            print(MENU)
            opcao = input("Escolha uma opção: ").strip()
            if opcao == "0":
                print("Encerrando.")
                break
            acao = ACOES.get(opcao)
            if acao is None:
                print("  Opção inválida.")
                continue
            try:
                acao(bib)
            except BibliotecaError as erro:
                print(f"  Erro: {erro}")
    except (KeyboardInterrupt, EOFError):
        print("\nEncerrando.")
    finally:
        repo.fechar()


if __name__ == "__main__":
    main()

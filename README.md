# Sistema de Gerenciamento de Biblioteca

Projeto Integrado Síntese – Dados | Ciência de Dados | Universidade Anhanguera

Aplicação de console em Python para catalogação, empréstimo e devolução de livros, com persistência em SQLite.

## Funcionalidades

- Cadastro de livros (título, autor, ano, número de cópias) e de usuários (nome, contato)
- Empréstimo com verificação de disponibilidade e devolução
- Consulta por título, autor ou ano
- Relatórios: livros disponíveis, livros emprestados e usuários cadastrados

## Estrutura

| Arquivo | Responsabilidade |
| --- | --- |
| `modelos.py` | Classes `Livro`, `Usuario` e `Emprestimo` |
| `excecoes.py` | Exceções de domínio |
| `repositorio.py` | Acesso ao SQLite (esquema e comandos SQL) |
| `biblioteca.py` | Regras de negócio |
| `main.py` | Menu de console |
| `test_biblioteca.py` | Testes automatizados |

## Como executar

Requer Python 3.10 ou superior. Não há dependências externas.

```
python main.py
```

O banco `biblioteca.db` é criado automaticamente na primeira execução.

## Testes

```
python -m unittest -v
```

## Autor

Silas Marques Farias

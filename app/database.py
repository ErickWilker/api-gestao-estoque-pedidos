"""Conexão e criação das tabelas do banco SQLite.

Usamos apenas a biblioteca padrão `sqlite3`, então a API não depende de
nenhum servidor de banco de dados externo: o banco é um arquivo local.
O caminho do arquivo pode ser alterado pela variável de ambiente
ESTOQUE_DB_PATH (os testes usam isso para trabalhar com um banco temporário).
"""

import os
import sqlite3

# Nome das tabelas / estrutura do banco
SCHEMA = """
CREATE TABLE IF NOT EXISTS fornecedores (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    nome     TEXT NOT NULL,
    cnpj     TEXT,
    email    TEXT,
    telefone TEXT
);

CREATE TABLE IF NOT EXISTS produtos (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    nome           TEXT NOT NULL,
    sku            TEXT NOT NULL UNIQUE,
    unidade        TEXT NOT NULL DEFAULT 'un',
    preco_custo    REAL NOT NULL DEFAULT 0,
    estoque_atual  INTEGER NOT NULL DEFAULT 0,
    estoque_minimo INTEGER NOT NULL DEFAULT 0,
    fornecedor_id  INTEGER REFERENCES fornecedores (id)
);

CREATE TABLE IF NOT EXISTS pedidos (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    produto_id     INTEGER NOT NULL REFERENCES produtos (id),
    fornecedor_id  INTEGER NOT NULL REFERENCES fornecedores (id),
    quantidade     INTEGER NOT NULL,
    preco_unitario REAL NOT NULL,
    status         TEXT NOT NULL DEFAULT 'PENDENTE',
    data_criacao   TEXT NOT NULL,
    data_atualizacao TEXT NOT NULL
);
"""


def caminho_banco() -> str:
    """Retorna o caminho do arquivo do banco (padrão: estoque.db)."""
    return os.environ.get("ESTOQUE_DB_PATH", "estoque.db")


def conectar() -> sqlite3.Connection:
    """Abre uma conexão com o banco e devolve linhas como dicionários."""
    conn = sqlite3.connect(caminho_banco())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def criar_tabelas() -> None:
    """Cria as tabelas caso ainda não existam."""
    conn = conectar()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()

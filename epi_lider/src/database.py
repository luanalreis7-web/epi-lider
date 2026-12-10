"""Persistência em SQLite (biblioteca padrão, custo zero)."""
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

import config

ESQUEMA: str = """
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    login TEXT UNIQUE NOT NULL,
    senha_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    perfil TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS epis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    numero_ca TEXT NOT NULL,
    validade_ca TEXT NOT NULL,
    quantidade INTEGER NOT NULL DEFAULT 0 CHECK (quantidade >= 0),
    custo_unitario REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS funcionarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    setor TEXT NOT NULL,
    matricula TEXT UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS treinamentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    funcionario_id INTEGER NOT NULL REFERENCES funcionarios(id),
    norma TEXT NOT NULL,
    data_realizacao TEXT NOT NULL,
    validade TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS entregas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    funcionario_id INTEGER NOT NULL REFERENCES funcionarios(id),
    epi_id INTEGER NOT NULL REFERENCES epis(id),
    numero_ca TEXT NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    data_hora TEXT NOT NULL,
    hash_anterior TEXT NOT NULL,
    hash_assinatura TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS ocorrencias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    funcionario_id INTEGER REFERENCES funcionarios(id),
    epi_id INTEGER REFERENCES epis(id),
    setor TEXT NOT NULL,
    tipo TEXT NOT NULL,
    quantidade INTEGER NOT NULL DEFAULT 1,
    descricao TEXT,
    custo_reposicao REAL NOT NULL DEFAULT 0,
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_entregas_data ON entregas(data_hora);
CREATE INDEX IF NOT EXISTS idx_ocorrencias_data ON ocorrencias(data);
"""


def conectar() -> sqlite3.Connection:
    config.CAMINHO_BANCO.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(config.CAMINHO_BANCO)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


@contextmanager
def transacao() -> Iterator[sqlite3.Connection]:
    """Abre conexão, confirma (commit) no sucesso e desfaz (rollback) no erro."""
    conexao = conectar()
    try:
        yield conexao
        conexao.commit()
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()


def consultar(sql: str, parametros: tuple = ()) -> list[sqlite3.Row]:
    """Executa um SELECT e devolve todas as linhas."""
    conexao = conectar()
    try:
        return conexao.execute(sql, parametros).fetchall()
    finally:
        conexao.close()


def inicializar_banco() -> None:
    with transacao() as conexao:
        conexao.executescript(ESQUEMA)

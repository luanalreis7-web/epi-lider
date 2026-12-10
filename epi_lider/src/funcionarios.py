"""Funcionários e treinamentos (NRs)."""
import sqlite3
from datetime import datetime, timedelta

import config
from src import validacao
from src.database import consultar, transacao
from src.erros import ErroNegocio
from src.modelos import Funcionario


def cadastrar_funcionario(nome: str, setor: str, matricula: str) -> int:
    nome = validacao.validar_texto(nome, "Nome")
    setor = validacao.validar_opcao(setor, config.SETORES, "Setor")
    matricula = validacao.validar_texto(matricula, "Matrícula", 1, 20)
    try:
        with transacao() as con:
            cursor = con.execute(
                "INSERT INTO funcionarios (nome, setor, matricula) VALUES (?,?,?)",
                (nome, setor, matricula),
            )
            return int(cursor.lastrowid)
    except sqlite3.IntegrityError:
        raise ErroNegocio(f"A matrícula '{matricula}' já está cadastrada.") from None


def listar_funcionarios() -> list[Funcionario]:
    linhas = consultar("SELECT * FROM funcionarios ORDER BY nome")
    return [Funcionario(**dict(l)) for l in linhas]


def buscar_por_matricula(matricula: str) -> Funcionario:
    linhas = consultar("SELECT * FROM funcionarios WHERE matricula = ?", (matricula.strip(),))
    if not linhas:
        raise ErroNegocio("Matrícula não encontrada.")
    return Funcionario(**dict(linhas[0]))


def registrar_treinamento(funcionario_id: int, norma: str, data_realizacao: str) -> str:
    """Registra o treinamento e devolve a data de validade (AAAA-MM-DD)."""
    norma = validacao.validar_opcao(norma, list(config.NR_VALIDADE_DIAS), "Norma")
    realizacao: str = validacao.validar_data(data_realizacao, "Data de realização")
    dias: int = config.NR_VALIDADE_DIAS[norma]
    validade: str = (
        datetime.strptime(realizacao, config.FORMATO_DATA) + timedelta(days=dias)
    ).strftime(config.FORMATO_DATA)
    if not consultar("SELECT 1 FROM funcionarios WHERE id = ?", (funcionario_id,)):
        raise ErroNegocio("Funcionário não encontrado.")
    with transacao() as con:
        con.execute(
            "INSERT INTO treinamentos (funcionario_id, norma, data_realizacao, validade) "
            "VALUES (?,?,?,?)",
            (funcionario_id, norma, realizacao, validade),
        )
    return validade


def listar_treinamentos() -> list[dict]:
    linhas = consultar(
        "SELECT f.nome, f.setor, t.norma, t.data_realizacao, t.validade "
        "FROM treinamentos t JOIN funcionarios f ON f.id = t.funcionario_id "
        "ORDER BY f.nome, t.norma, t.data_realizacao"
    )
    return [dict(l) for l in linhas]

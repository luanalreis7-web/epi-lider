"""Cadastro de EPIs e movimentação de estoque."""
import sqlite3

from src import validacao
from src.database import consultar, transacao
from src.erros import ErroNegocio
from src.modelos import EPI


def cadastrar_epi(nome: str, numero_ca: str, validade_ca: str,
                  quantidade: int | str, custo_unitario: float | str) -> int:
    nome = validacao.validar_texto(nome, "Nome do EPI")
    numero_ca = validacao.validar_ca(numero_ca)
    validade_ca = validacao.validar_data(validade_ca, "Validade do CA")
    qtd: int = validacao.validar_inteiro(quantidade, "Quantidade", 0)
    custo: float = validacao.validar_decimal(custo_unitario, "Custo unitário", 0.0)
    with transacao() as con:
        cursor = con.execute(
            "INSERT INTO epis (nome, numero_ca, validade_ca, quantidade, custo_unitario) "
            "VALUES (?,?,?,?,?)",
            (nome, numero_ca, validade_ca, qtd, custo),
        )
        return int(cursor.lastrowid)


def listar_epis() -> list[EPI]:
    return [EPI(**dict(l)) for l in consultar("SELECT * FROM epis ORDER BY nome")]


def buscar_epi(epi_id: int) -> EPI:
    linhas = consultar("SELECT * FROM epis WHERE id = ?", (epi_id,))
    if not linhas:
        raise ErroNegocio("EPI não encontrado.")
    return EPI(**dict(linhas[0]))


def repor_estoque(epi_id: int, quantidade: int | str) -> int:
    """Soma unidades ao estoque e devolve o novo total."""
    qtd: int = validacao.validar_inteiro(quantidade, "Quantidade", 1)
    with transacao() as con:
        cursor = con.execute(
            "UPDATE epis SET quantidade = quantidade + ? WHERE id = ?", (qtd, epi_id)
        )
        if cursor.rowcount == 0:
            raise ErroNegocio("EPI não encontrado.")
    return buscar_epi(epi_id).quantidade


def baixar_estoque(epi_id: int, quantidade: int,
                   con: sqlite3.Connection | None = None) -> None:
    """Retira unidades do estoque, impedindo saldo negativo.

    Se `con` for informada, participa da transação do chamador.
    """
    if con is None:
        with transacao() as nova:
            baixar_estoque(epi_id, quantidade, nova)
        return
    cursor = con.execute(
        "UPDATE epis SET quantidade = quantidade - ? WHERE id = ? AND quantidade >= ?",
        (quantidade, epi_id, quantidade),
    )
    if cursor.rowcount == 0:
        raise ErroNegocio("Estoque insuficiente para esta operação.")

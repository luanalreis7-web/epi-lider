"""Ficha digital: assinatura eletrônica com SHA-256 + data/hora.

Cada assinatura inclui o hash da anterior (cadeia). Assim, alterar OU apagar
qualquer registro é detectado por `verificar_cadeia`.
"""
import hashlib
from datetime import datetime

import config
from src import estoque, validacao
from src.database import consultar, transacao
from src.erros import ErroNegocio
from src.modelos import Entrega


def gerar_hash_entrega(funcionario_id: int, epi_id: int, numero_ca: str,
                       quantidade: int, data_hora: str, hash_anterior: str) -> str:
    conteudo: str = "|".join(
        str(p) for p in (funcionario_id, epi_id, numero_ca, quantidade,
                         data_hora, hash_anterior)
    )
    return hashlib.sha256(conteudo.encode("utf-8")).hexdigest()


def registrar_entrega(funcionario_id: int, epi_id: int, quantidade: int | str,
                      data_hora: str | None = None) -> Entrega:
    """Grava a entrega, baixa o estoque e assina com SHA-256 (tudo ou nada)."""
    qtd: int = validacao.validar_inteiro(
        quantidade, "Quantidade", 1, config.QUANTIDADE_MAXIMA_ENTREGA
    )
    momento: str = data_hora or datetime.now().strftime(config.FORMATO_DATA_HORA)
    with transacao() as con:
        con.execute("BEGIN IMMEDIATE")  # trava para manter a cadeia consistente
        if con.execute("SELECT 1 FROM funcionarios WHERE id = ?",
                       (funcionario_id,)).fetchone() is None:
            raise ErroNegocio("Funcionário não encontrado.")
        epi = con.execute("SELECT * FROM epis WHERE id = ?", (epi_id,)).fetchone()
        if epi is None:
            raise ErroNegocio("EPI não encontrado.")
        if epi["validade_ca"] < momento[:10]:
            raise ErroNegocio(
                f"CA {epi['numero_ca']} vencido em {validacao.data_br(epi['validade_ca'])}. "
                "Entrega bloqueada."
            )
        estoque.baixar_estoque(epi_id, qtd, con)
        ultimo = con.execute(
            "SELECT hash_assinatura FROM entregas ORDER BY id DESC LIMIT 1"
        ).fetchone()
        anterior: str = ultimo["hash_assinatura"] if ultimo else config.HASH_INICIAL
        assinatura: str = gerar_hash_entrega(
            funcionario_id, epi_id, epi["numero_ca"], qtd, momento, anterior
        )
        cursor = con.execute(
            "INSERT INTO entregas (funcionario_id, epi_id, numero_ca, quantidade, "
            "data_hora, hash_anterior, hash_assinatura) VALUES (?,?,?,?,?,?,?)",
            (funcionario_id, epi_id, epi["numero_ca"], qtd, momento, anterior, assinatura),
        )
        return Entrega(int(cursor.lastrowid), funcionario_id, epi_id,
                       epi["numero_ca"], qtd, momento, anterior, assinatura)


def hash_confere(entrega: Entrega) -> bool:
    """Recalcula o hash e compara com o gravado (detecta alteração do registro)."""
    recalculado: str = gerar_hash_entrega(
        entrega.funcionario_id, entrega.epi_id, entrega.numero_ca,
        entrega.quantidade, entrega.data_hora, entrega.hash_anterior,
    )
    return recalculado == entrega.hash_assinatura


def verificar_cadeia() -> list[int]:
    """Devolve os IDs das entregas adulteradas (lista vazia = tudo íntegro)."""
    suspeitas: list[int] = []
    esperado: str = config.HASH_INICIAL
    for linha in consultar("SELECT * FROM entregas ORDER BY id"):
        entrega = Entrega(**dict(linha))
        if entrega.hash_anterior != esperado or not hash_confere(entrega):
            suspeitas.append(entrega.id)
        esperado = entrega.hash_assinatura
    return suspeitas


def listar_entregas(limite: int = 30) -> list[dict]:
    linhas = consultar(
        "SELECT e.id, e.data_hora, f.nome AS funcionario, f.setor, p.nome AS epi, "
        "e.numero_ca, e.quantidade, e.hash_assinatura "
        "FROM entregas e JOIN funcionarios f ON f.id = e.funcionario_id "
        "JOIN epis p ON p.id = e.epi_id ORDER BY e.id DESC LIMIT ?",
        (limite,),
    )
    return [dict(l) for l in linhas]

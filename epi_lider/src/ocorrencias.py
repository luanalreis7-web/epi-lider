"""Registro de ocorrências: avarias, perdas, acidentes e CAT."""
from datetime import date

import config
from src import validacao
from src.database import consultar, transacao
from src.erros import ErroNegocio


def registrar_ocorrencia(tipo: str, descricao: str, funcionario_id: int | None = None,
                         setor: str | None = None, epi_id: int | None = None,
                         quantidade: int | str = 1, custo_reposicao: float | str | None = None,
                         data: str | None = None) -> int:
    tipo = validacao.validar_opcao(tipo, config.TIPOS_OCORRENCIA, "Tipo")
    descricao = validacao.validar_texto(descricao, "Descrição", 3, 300)
    qtd: int = validacao.validar_inteiro(quantidade, "Quantidade", 1)
    data_iso: str = validacao.validar_data(data or date.today().isoformat())

    if funcionario_id is not None:
        linhas = consultar("SELECT setor FROM funcionarios WHERE id = ?", (funcionario_id,))
        if not linhas:
            raise ErroNegocio("Funcionário não encontrado.")
        setor = linhas[0]["setor"]
    if setor is None:
        raise ErroNegocio("Informe o funcionário ou o setor.")
    setor = validacao.validar_opcao(setor, config.SETORES, "Setor")

    custo: float = 0.0
    if custo_reposicao is not None:
        custo = validacao.validar_decimal(custo_reposicao, "Custo de reposição")
    elif epi_id is not None and tipo in config.TIPOS_COM_CUSTO:
        linhas = consultar("SELECT custo_unitario FROM epis WHERE id = ?", (epi_id,))
        if not linhas:
            raise ErroNegocio("EPI não encontrado.")
        custo = round(linhas[0]["custo_unitario"] * qtd, 2)

    with transacao() as con:
        cursor = con.execute(
            "INSERT INTO ocorrencias (funcionario_id, epi_id, setor, tipo, quantidade, "
            "descricao, custo_reposicao, data) VALUES (?,?,?,?,?,?,?,?)",
            (funcionario_id, epi_id, setor, tipo, qtd, descricao, custo, data_iso),
        )
        return int(cursor.lastrowid)

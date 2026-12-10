"""Indicadores de prevenção (etapa Check do PDCA)."""
import config
from src.database import consultar

_SQL_ENTREGAS: str = (
    "SELECT f.setor AS setor, SUM(e.quantidade) AS total FROM entregas e "
    "JOIN funcionarios f ON f.id = e.funcionario_id "
    "WHERE substr(e.data_hora, 1, 7) = ? GROUP BY f.setor"
)
_SQL_AVARIAS: str = (
    "SELECT setor, SUM(quantidade) AS total FROM ocorrencias "
    "WHERE tipo = 'avaria' AND substr(data, 1, 7) = ? GROUP BY setor"
)
_SQL_CUSTOS: str = (
    "SELECT setor, SUM(custo_reposicao) AS total FROM ocorrencias "
    "WHERE tipo IN ('avaria', 'perda') AND substr(data, 1, 7) = ? GROUP BY setor"
)
_SQL_CAT: str = (
    "SELECT setor, COUNT(*) AS total FROM ocorrencias "
    "WHERE tipo = 'CAT' AND substr(data, 1, 7) = ? GROUP BY setor"
)


def _por_setor(sql: str, mes: str) -> dict[str, float]:
    return {l["setor"]: float(l["total"] or 0) for l in consultar(sql, (mes,))}


def taxa_avaria_por_setor(mes: str) -> dict[str, float]:
    """mes no formato AAAA-MM. Taxa = peças avariadas / peças entregues."""
    entregas = _por_setor(_SQL_ENTREGAS, mes)
    avarias = _por_setor(_SQL_AVARIAS, mes)
    return {
        setor: round(avarias.get(setor, 0) / entregas[setor], 4) if entregas.get(setor) else 0.0
        for setor in config.SETORES
    }


def custo_reposicao_por_setor(mes: str) -> dict[str, float]:
    custos = _por_setor(_SQL_CUSTOS, mes)
    return {setor: round(custos.get(setor, 0.0), 2) for setor in config.SETORES}


def resumo_mensal(mes: str) -> dict[str, dict[str, float]]:
    """Tabela completa por setor: entregas, avarias, taxa, custo e CAT."""
    entregas = _por_setor(_SQL_ENTREGAS, mes)
    avarias = _por_setor(_SQL_AVARIAS, mes)
    taxas = taxa_avaria_por_setor(mes)
    custos = custo_reposicao_por_setor(mes)
    cats = _por_setor(_SQL_CAT, mes)
    return {
        setor: {
            "entregas": int(entregas.get(setor, 0)),
            "avarias": int(avarias.get(setor, 0)),
            "taxa_avaria": taxas[setor],
            "custo_reposicao": custos[setor],
            "cat": int(cats.get(setor, 0)),
        }
        for setor in config.SETORES
    }


def historico_ocorrencias(tipo: str | None = None, limite: int = 50) -> list[dict]:
    sql: str = (
        "SELECT o.id, o.data, o.setor, o.tipo, COALESCE(f.nome, '-') AS funcionario, "
        "o.descricao, o.custo_reposicao FROM ocorrencias o "
        "LEFT JOIN funcionarios f ON f.id = o.funcionario_id "
    )
    parametros: tuple = ()
    if tipo:
        sql += "WHERE o.tipo = ? "
        parametros = (tipo,)
    sql += "ORDER BY o.data DESC, o.id DESC LIMIT ?"
    return [dict(l) for l in consultar(sql, parametros + (limite,))]


def acoes_recomendadas(mes: str) -> list[str]:
    """Etapa Act do PDCA: transforma os números em ações práticas."""
    acoes: list[str] = []
    for setor, dados in resumo_mensal(mes).items():
        if dados["taxa_avaria"] > config.TAXA_AVARIA_LIMITE:
            acoes.append(
                f"{setor}: taxa de avarias {dados['taxa_avaria'] * 100:.1f}% acima do limite "
                f"de {config.TAXA_AVARIA_LIMITE * 100:.0f}%. Revisar treinamento de uso e "
                "especificação do EPI.")
        if dados["custo_reposicao"] > config.VALOR_MAXIMO_DESPERDICIO:
            acoes.append(
                f"{setor}: custo de reposição R$ {dados['custo_reposicao']:.2f} acima do "
                f"teto de R$ {config.VALOR_MAXIMO_DESPERDICIO:.2f}. Auditar uso e descarte.")
        if dados["cat"] > 0:
            acoes.append(
                f"{setor}: {dados['cat']} CAT no mês. Investigar causa raiz e revisar o PPRA/PGR.")
    if not acoes:
        acoes.append("Nenhum indicador acima dos limites neste mês.")
    return acoes

"""Alertas inteligentes: cruzam estoque mínimo, validade do CA e reciclagem de NR."""
from datetime import date, datetime

import config
from src import estoque, funcionarios
from src.database import consultar
from src.modelos import Alerta


def _dias_ate(data_iso: str, hoje: date) -> int:
    return (datetime.strptime(data_iso, config.FORMATO_DATA).date() - hoje).days


def alertas_estoque() -> list[Alerta]:
    resultado: list[Alerta] = []
    for epi in estoque.listar_epis():
        if epi.quantidade == 0:
            resultado.append(Alerta(config.NIVEL_CRITICO, "Estoque",
                                    f"'{epi.nome}' está ZERADO."))
        elif epi.quantidade < config.ESTOQUE_MINIMO_EPI:
            resultado.append(Alerta(
                config.NIVEL_ATENCAO, "Estoque",
                f"'{epi.nome}': {epi.quantidade} un. (mínimo {config.ESTOQUE_MINIMO_EPI})."))
    return resultado


def alertas_validade_ca(hoje: date | None = None) -> list[Alerta]:
    hoje = hoje or date.today()
    resultado: list[Alerta] = []
    for epi in estoque.listar_epis():
        dias: int = _dias_ate(epi.validade_ca, hoje)
        if dias < 0:
            resultado.append(Alerta(
                config.NIVEL_CRITICO, "CA",
                f"CA {epi.numero_ca} de '{epi.nome}' VENCIDO há {-dias} dia(s). "
                f"{epi.quantidade} un. em estoque: não entregar."))
        elif dias <= config.DIAS_ALERTA_VENCIMENTO:
            resultado.append(Alerta(
                config.NIVEL_ATENCAO, "CA",
                f"CA {epi.numero_ca} de '{epi.nome}' vence em {dias} dia(s)."))
    return resultado


def alertas_reciclagem_nr(hoje: date | None = None) -> list[Alerta]:
    hoje = hoje or date.today()
    resultado: list[Alerta] = []
    pessoas = {f.id: f for f in funcionarios.listar_funcionarios()}

    registros = consultar(
        "SELECT funcionario_id, norma, MAX(validade) AS validade "
        "FROM treinamentos GROUP BY funcionario_id, norma"
    )
    feitos: set[tuple[int, str]] = set()
    for linha in registros:
        feitos.add((linha["funcionario_id"], linha["norma"]))
        pessoa = pessoas[linha["funcionario_id"]]
        dias: int = _dias_ate(linha["validade"], hoje)
        if dias < 0:
            resultado.append(Alerta(
                config.NIVEL_CRITICO, "NR",
                f"{pessoa.nome}: {linha['norma']} VENCIDA há {-dias} dia(s). Reciclar."))
        elif dias <= config.DIAS_ALERTA_VENCIMENTO:
            resultado.append(Alerta(
                config.NIVEL_ATENCAO, "NR",
                f"{pessoa.nome}: {linha['norma']} vence em {dias} dia(s)."))

    for pessoa in pessoas.values():
        for norma in config.NR_OBRIGATORIAS_POR_SETOR.get(pessoa.setor, []):
            if (pessoa.id, norma) not in feitos:
                resultado.append(Alerta(
                    config.NIVEL_CRITICO, "NR",
                    f"{pessoa.nome} ({pessoa.setor}): sem registro de {norma}."))
    return resultado


def alertas_cruzados(hoje: date | None = None) -> list[Alerta]:
    """EPI com CA vencido/vencendo E estoque baixo: compra urgente."""
    hoje = hoje or date.today()
    resultado: list[Alerta] = []
    for epi in estoque.listar_epis():
        ca_ruim: bool = _dias_ate(epi.validade_ca, hoje) <= config.DIAS_ALERTA_VENCIMENTO
        if ca_ruim and epi.quantidade < config.ESTOQUE_MINIMO_EPI:
            resultado.append(Alerta(
                config.NIVEL_CRITICO, "Compra",
                f"'{epi.nome}': CA vencendo/vencido e estoque baixo. "
                "Comprar lote com CA novo."))
    return resultado


def todos_alertas(hoje: date | None = None) -> list[Alerta]:
    lista: list[Alerta] = (
        alertas_estoque() + alertas_validade_ca(hoje)
        + alertas_reciclagem_nr(hoje) + alertas_cruzados(hoje)
    )
    ordem: dict[str, int] = {config.NIVEL_CRITICO: 0, config.NIVEL_ATENCAO: 1}
    return sorted(lista, key=lambda a: ordem[a.nivel])

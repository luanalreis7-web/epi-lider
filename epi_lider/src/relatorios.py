"""Relatório comparativo mensal (etapa Act do PDCA): CSV e TXT."""
import csv
from datetime import datetime
from pathlib import Path

import config
from src import alertas, estoque, indicadores, validacao


def _preparar_pasta() -> None:
    config.PASTA_RELATORIOS.mkdir(parents=True, exist_ok=True)


def exportar_comparativo_csv(mes_atual: str, mes_anterior: str | None = None) -> Path:
    mes_anterior = mes_anterior or validacao.mes_anterior(mes_atual)
    ant = indicadores.resumo_mensal(mes_anterior)
    atu = indicadores.resumo_mensal(mes_atual)
    _preparar_pasta()
    caminho: Path = config.PASTA_RELATORIOS / f"comparativo_{mes_anterior}_vs_{mes_atual}.csv"
    with open(caminho, "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow([
            "setor", f"entregas_{mes_anterior}", f"entregas_{mes_atual}",
            f"taxa_avaria_{mes_anterior}", f"taxa_avaria_{mes_atual}", "variacao_taxa",
            f"custo_{mes_anterior}", f"custo_{mes_atual}", "variacao_custo",
            f"cat_{mes_anterior}", f"cat_{mes_atual}",
        ])
        for setor in config.SETORES:
            a, b = ant[setor], atu[setor]
            escritor.writerow([
                setor, a["entregas"], b["entregas"],
                a["taxa_avaria"], b["taxa_avaria"],
                round(b["taxa_avaria"] - a["taxa_avaria"], 4),
                a["custo_reposicao"], b["custo_reposicao"],
                round(b["custo_reposicao"] - a["custo_reposicao"], 2),
                a["cat"], b["cat"],
            ])
    return caminho


def _sugestao_compras() -> list[str]:
    linhas: list[str] = []
    for epi in estoque.listar_epis():
        if epi.quantidade < config.ESTOQUE_MINIMO_EPI:
            comprar: int = config.ESTOQUE_MINIMO_EPI * 2 - epi.quantidade
            custo: float = comprar * epi.custo_unitario
            linhas.append(f"- {epi.nome}: comprar {comprar} un. (~R$ {custo:.2f})")
    return linhas or ["- Nenhuma compra necessária."]


def exportar_resumo_txt(mes_atual: str, mes_anterior: str | None = None) -> Path:
    mes_anterior = mes_anterior or validacao.mes_anterior(mes_atual)
    ant = indicadores.resumo_mensal(mes_anterior)
    atu = indicadores.resumo_mensal(mes_atual)
    lista_alertas = alertas.todos_alertas()

    linhas: list[str] = [
        "RELATÓRIO GERENCIAL DE EPIs - Líder Comércio de Madeiras e Transporte",
        f"Comparativo: {mes_anterior} x {mes_atual}",
        f"Gerado em: {datetime.now():%d/%m/%Y %H:%M}",
        "",
        f"{'Setor':<16}{'Taxa ant.':>11}{'Taxa atual':>12}{'Custo ant.':>13}{'Custo atual':>13}",
        "-" * 65,
    ]
    for setor in config.SETORES:
        a, b = ant[setor], atu[setor]
        linhas.append(
            f"{setor:<16}{a['taxa_avaria'] * 100:>10.1f}%{b['taxa_avaria'] * 100:>11.1f}%"
            f"{a['custo_reposicao']:>13.2f}{b['custo_reposicao']:>13.2f}")
    linhas += ["", "AÇÕES RECOMENDADAS (Act)"]
    linhas += [f"- {acao}" for acao in indicadores.acoes_recomendadas(mes_atual)]
    linhas += ["", "SUGESTÃO DE COMPRAS"] + _sugestao_compras()
    linhas += ["", f"ALERTAS ATIVOS ({len(lista_alertas)})"]
    linhas += [f"- [{a.nivel}] {a.mensagem}" for a in lista_alertas] or ["- Nenhum."]

    _preparar_pasta()
    caminho: Path = config.PASTA_RELATORIOS / f"resumo_{mes_atual}.txt"
    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return caminho

"""Validação de entradas. Todas as funções levantam ValueError com mensagem clara."""
import re
from datetime import datetime

from config import FORMATO_DATA


def validar_texto(valor: str, campo: str, minimo: int = 2, maximo: int = 100) -> str:
    texto: str = str(valor).strip()
    if not minimo <= len(texto) <= maximo:
        raise ValueError(f"{campo} deve ter entre {minimo} e {maximo} caracteres.")
    return texto


def validar_inteiro(valor: str | int, campo: str, minimo: int = 0,
                    maximo: int | None = None) -> int:
    try:
        numero: int = int(str(valor).strip())
    except ValueError:
        raise ValueError(f"{campo} deve ser um número inteiro.") from None
    if numero < minimo:
        raise ValueError(f"{campo} deve ser no mínimo {minimo}.")
    if maximo is not None and numero > maximo:
        raise ValueError(f"{campo} deve ser no máximo {maximo}.")
    return numero


def validar_decimal(valor: str | float, campo: str, minimo: float = 0.0) -> float:
    try:
        numero: float = float(str(valor).strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"{campo} deve ser um número (ex.: 12,50).") from None
    if numero < minimo:
        raise ValueError(f"{campo} deve ser no mínimo {minimo}.")
    return round(numero, 2)


def validar_data(valor: str, campo: str = "Data") -> str:
    """Aceita AAAA-MM-DD ou DD/MM/AAAA e devolve AAAA-MM-DD."""
    texto: str = str(valor).strip()
    for formato in (FORMATO_DATA, "%d/%m/%Y"):
        try:
            return datetime.strptime(texto, formato).strftime(FORMATO_DATA)
        except ValueError:
            continue
    raise ValueError(f"{campo} inválida. Use DD/MM/AAAA (ex.: 31/12/2026).")


def validar_mes(valor: str) -> str:
    """Aceita AAAA-MM ou MM/AAAA e devolve AAAA-MM."""
    texto: str = str(valor).strip()
    for formato in ("%Y-%m", "%m/%Y"):
        try:
            return datetime.strptime(texto, formato).strftime("%Y-%m")
        except ValueError:
            continue
    raise ValueError("Mês inválido. Use MM/AAAA (ex.: 12/2026).")


def validar_ca(valor: str) -> str:
    texto: str = str(valor).strip()
    if not re.fullmatch(r"\d{1,6}", texto):
        raise ValueError("O número do CA deve conter apenas dígitos (até 6).")
    return texto


def validar_opcao(valor: str, opcoes: list[str], campo: str) -> str:
    for opcao in opcoes:
        if str(valor).strip().lower() == opcao.lower():
            return opcao
    raise ValueError(f"{campo} inválido. Opções: {', '.join(opcoes)}.")


def data_br(data_iso: str) -> str:
    return datetime.strptime(data_iso[:10], FORMATO_DATA).strftime("%d/%m/%Y")


def mes_anterior(mes: str) -> str:
    ano, numero = (int(parte) for parte in mes.split("-"))
    if numero == 1:
        return f"{ano - 1}-12"
    return f"{ano}-{numero - 1:02d}"

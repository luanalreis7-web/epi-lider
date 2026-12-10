"""Exceções do sistema."""


class ErroNegocio(Exception):
    """Regra de negócio violada (estoque insuficiente, CA vencido, etc.)."""


class OperacaoCancelada(Exception):
    """O usuário digitou 'cancelar' durante uma operação."""

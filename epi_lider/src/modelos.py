"""Modelos de dados com type hints."""
from dataclasses import dataclass


@dataclass
class EPI:
    id: int
    nome: str
    numero_ca: str
    validade_ca: str      # AAAA-MM-DD
    quantidade: int
    custo_unitario: float


@dataclass
class Funcionario:
    id: int
    nome: str
    setor: str
    matricula: str


@dataclass
class Entrega:
    id: int
    funcionario_id: int
    epi_id: int
    numero_ca: str
    quantidade: int
    data_hora: str
    hash_anterior: str
    hash_assinatura: str


@dataclass
class Alerta:
    nivel: str        # config.NIVEL_CRITICO ou NIVEL_ATENCAO
    categoria: str    # Estoque, CA, NR, Compra
    mensagem: str

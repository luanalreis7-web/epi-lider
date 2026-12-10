"""Dados de demonstração para testar alertas e indicadores rapidamente."""
from datetime import date, timedelta

from src import assinatura, estoque, funcionarios, ocorrencias
from src.database import consultar


def popular() -> bool:
    """Carrega dados fictícios. Retorna False se o banco já tiver EPIs."""
    if consultar("SELECT 1 FROM epis LIMIT 1"):
        return False
    hoje: date = date.today()
    mes_ant: str = (hoje.replace(day=1) - timedelta(days=1)).replace(day=15).isoformat()

    def em(dias: int) -> str:
        return (hoje + timedelta(days=dias)).isoformat()

    capacete = estoque.cadastrar_epi("Capacete de segurança", "31469", em(400), 40, 25.90)
    luva = estoque.cadastrar_epi("Luva de raspa", "28953", em(20), 12, 18.50)
    protetor = estoque.cadastrar_epi("Protetor auricular", "5745", em(300), 50, 2.80)
    botina = estoque.cadastrar_epi("Botina de segurança", "40012", em(500), 8, 129.90)
    oculos = estoque.cadastrar_epi("Óculos de proteção", "11456", em(-10), 15, 12.00)

    joao = funcionarios.cadastrar_funcionario("João Silva", "Serraria", "1001")
    maria = funcionarios.cadastrar_funcionario("Maria Souza", "Serraria", "1002")
    carlos = funcionarios.cadastrar_funcionario("Carlos Lima", "Transporte", "2001")
    ana = funcionarios.cadastrar_funcionario("Ana Pereira", "Pátio", "3001")
    pedro = funcionarios.cadastrar_funcionario("Pedro Alves", "Manutenção", "4001")
    funcionarios.cadastrar_funcionario("Lúcia Rocha", "Administrativo", "5001")

    def passado(dias: int) -> str:
        return (hoje - timedelta(days=dias)).isoformat()

    funcionarios.registrar_treinamento(joao, "NR-06", passado(340))   # vence em ~25 dias
    funcionarios.registrar_treinamento(joao, "NR-12", passado(800))   # vencida
    funcionarios.registrar_treinamento(maria, "NR-06", passado(60))
    funcionarios.registrar_treinamento(maria, "NR-12", passado(100))
    funcionarios.registrar_treinamento(carlos, "NR-06", passado(30))  # falta NR-11
    funcionarios.registrar_treinamento(ana, "NR-06", passado(30))
    funcionarios.registrar_treinamento(ana, "NR-11", passado(30))
    funcionarios.registrar_treinamento(pedro, "NR-06", passado(30))   # faltam NR-10 e NR-35

    # Mês anterior
    for func, epi, qtd in [(joao, capacete, 1), (joao, luva, 2), (maria, luva, 2),
                           (carlos, capacete, 1), (pedro, botina, 1), (ana, oculos, 2)]:
        assinatura.registrar_entrega(func, epi, qtd, f"{mes_ant} 09:00:00")
    ocorrencias.registrar_ocorrencia("avaria", "Luva rasgada na serra", joao,
                                     epi_id=luva, data=mes_ant)
    ocorrencias.registrar_ocorrencia("avaria", "Óculos riscado", ana,
                                     epi_id=oculos, data=mes_ant)

    # Mês atual
    for func, epi, qtd in [(joao, luva, 2), (maria, protetor, 1), (carlos, botina, 1),
                           (pedro, capacete, 1)]:
        assinatura.registrar_entrega(func, epi, qtd)
    ocorrencias.registrar_ocorrencia("avaria", "Luvas queimadas", joao, epi_id=luva, quantidade=2)
    ocorrencias.registrar_ocorrencia("perda", "Botina perdida no pátio", carlos, epi_id=botina)
    ocorrencias.registrar_ocorrencia("CAT", "Corte leve na mão, sem afastamento", pedro)
    return True

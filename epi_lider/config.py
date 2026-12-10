"""Constantes globais do sistema (UPPER_SNAKE_CASE).

Todas as regras de negócio ficam aqui: para mudar um limite, altere só este arquivo.
"""
from pathlib import Path

# --- Caminhos -------------------------------------------------------------
BASE_DIR: Path = Path(__file__).resolve().parent
CAMINHO_BANCO: Path = BASE_DIR / "data" / "epi.db"
PASTA_BACKUP: Path = BASE_DIR / "backups"
PASTA_RELATORIOS: Path = BASE_DIR / "relatorios"

# --- Regras de negócio ----------------------------------------------------
ESTOQUE_MINIMO_EPI: int = 10
DIAS_ALERTA_VENCIMENTO: int = 30
VALOR_MAXIMO_DESPERDICIO: float = 500.00   # R$ por mês, por setor
TAXA_AVARIA_LIMITE: float = 0.15           # 15% das peças entregues no mês
QUANTIDADE_MAXIMA_ENTREGA: int = 20        # por ficha de entrega

# --- Backup ---------------------------------------------------------------
MAX_BACKUPS_MANTIDOS: int = 7
INTERVALO_BACKUP_MINUTOS: int = 30

# --- Segurança ------------------------------------------------------------
TAMANHO_MINIMO_SENHA: int = 6
MAX_TENTATIVAS_LOGIN: int = 3
ITERACOES_HASH_SENHA: int = 100_000
LOGIN_ADMIN_PADRAO: str = "admin"
SENHA_ADMIN_PADRAO: str = "admin123"   # trocar no primeiro acesso!
HASH_INICIAL: str = "0" * 64           # início da cadeia de assinaturas

# --- Perfis e permissões --------------------------------------------------
PERFIL_ADMIN: str = "admin"
PERFIL_SST: str = "tecnico_sst"
PERFIL_ALMOXARIFE: str = "almoxarife"
PERFIS_VALIDOS: list[str] = [PERFIL_ADMIN, PERFIL_SST, PERFIL_ALMOXARIFE]

PERMISSOES: dict[str, set[str]] = {
    PERFIL_ADMIN: {
        "epis_consultar", "epis_gerenciar", "funcionarios_consultar",
        "funcionarios_gerenciar", "entregas_registrar", "entregas_consultar",
        "treinamentos", "ocorrencias", "alertas", "indicadores", "relatorios",
        "integridade", "administracao", "senha",
    },
    PERFIL_SST: {
        "epis_consultar", "funcionarios_consultar", "funcionarios_gerenciar",
        "entregas_consultar", "treinamentos", "ocorrencias", "alertas",
        "indicadores", "relatorios", "integridade", "senha",
    },
    PERFIL_ALMOXARIFE: {
        "epis_consultar", "epis_gerenciar", "funcionarios_consultar",
        "entregas_registrar", "entregas_consultar", "alertas", "senha",
    },
}

# --- Domínio --------------------------------------------------------------
SETORES: list[str] = ["Serraria", "Transporte", "Pátio", "Manutenção", "Administrativo"]
TIPOS_OCORRENCIA: list[str] = ["avaria", "perda", "acidente", "CAT"]
TIPOS_COM_CUSTO: list[str] = ["avaria", "perda"]

# Validade (em dias) de cada treinamento/reciclagem
NR_VALIDADE_DIAS: dict[str, int] = {
    "NR-06": 365, "NR-10": 730, "NR-11": 365, "NR-12": 730, "NR-35": 730,
}
# Treinamentos obrigatórios por setor
NR_OBRIGATORIAS_POR_SETOR: dict[str, list[str]] = {
    "Serraria": ["NR-06", "NR-12"],
    "Transporte": ["NR-06", "NR-11"],
    "Pátio": ["NR-06", "NR-11"],
    "Manutenção": ["NR-06", "NR-10", "NR-35"],
    "Administrativo": [],
}

NIVEL_CRITICO: str = "CRÍTICO"
NIVEL_ATENCAO: str = "ATENÇÃO"

FORMATO_DATA: str = "%Y-%m-%d"
FORMATO_DATA_HORA: str = "%Y-%m-%d %H:%M:%S"

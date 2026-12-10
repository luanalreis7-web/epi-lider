# Plataforma Digital de EPIs - Líder Comércio de Madeiras e Transporte

Sistema em Python (3.10+) para controlar entregas de EPIs com assinatura
eletrônica (SHA-256), alertas inteligentes, indicadores de prevenção e
relatório comparativo mensal. Baixo custo: só biblioteca padrão + `rich` (opcional).

## Instalação e execução
```
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py --demo           # --demo carrega dados de exemplo
```
Primeiro acesso: login `admin` / senha `admin123` (o sistema avisa para trocar).
Em qualquer pergunta, digite `cancelar` para voltar ao menu.

## Perfis
| Perfil | Pode |
|---|---|
| `admin` | tudo, incluindo usuários, backup e dados de exemplo |
| `tecnico_sst` | funcionários, treinamentos, ocorrências/CAT, alertas, indicadores, relatórios, integridade |
| `almoxarife` | cadastrar EPI, repor estoque, registrar/consultar entregas, alertas |

## Estrutura
```
main.py               ponto de entrada (login, backups ao iniciar/sair e periódico)
config.py             constantes (UPPER_SNAKE_CASE): limites, perfis, NRs, caminhos
src/database.py       SQLite, esquema e transações (commit/rollback)
src/validacao.py      validação de entradas (ValueError com mensagem clara)
src/auth.py           login, perfis, senha com PBKDF2-SHA256 + salt
src/estoque.py        cadastro de EPIs, reposição e baixa sem saldo negativo
src/funcionarios.py   funcionários e treinamentos (validade calculada por NR)
src/assinatura.py     ficha digital: hash SHA-256 encadeado + verificação
src/ocorrencias.py    avarias, perdas, acidentes e CAT (custo automático)
src/alertas.py        estoque mínimo, validade do CA, reciclagem de NR e cruzamentos
src/indicadores.py    taxa de avarias, custos, CAT e ações recomendadas
src/relatorios.py     comparativo mensal em CSV e TXT + sugestão de compras
src/backup.py         backup com API do SQLite, rotação e restauração
src/interface.py      menus por perfil (rich, com fallback em texto)
src/dados_exemplo.py  dados fictícios para demonstração
tests/                19 testes automatizados (unittest)
```

## Testes
```
python -m unittest discover -s tests -v
```

## Destaques técnicos
- **Assinatura encadeada:** cada entrega guarda o hash da anterior. Alterar ou
  apagar um registro é detectado em "Verificar integridade das assinaturas".
- **Entrega atômica:** estoque, CA e assinatura na mesma transação (tudo ou nada).
- **CA vencido bloqueia a entrega.**
- **Alertas cruzados:** CA vencendo + estoque baixo gera ordem de compra crítica.

## Ciclo PDCA
| Etapa | Onde |
|---|---|
| Plan | metas e limites em `config.py` |
| Do | entregas, treinamentos e ocorrências registrados |
| Check | alertas e indicadores (`alertas.py`, `indicadores.py`) |
| Act | ações recomendadas, sugestão de compras e relatório comparativo |

## Integrantes
(Luana Lorena, Sofia Laura)

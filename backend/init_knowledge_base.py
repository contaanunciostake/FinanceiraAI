#!/usr/bin/env python3
"""
Script to initialize and populate the Financial Knowledge Base with
curated Brazilian financial knowledge.
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.financial_rag import FinancialKnowledgeBase


def get_conhecimentos_imposto_renda():
    """Knowledge about income tax on investments."""
    return [
        {
            "texto": """Imposto de Renda sobre Acoes: Operacoes comuns (swing trade) tem aliquota de 15% sobre o lucro liquido.
            Day trade tem aliquota de 20%. Ha isencao para vendas de acoes ate R$ 20.000 por mes em operacoes comuns.
            O imposto deve ser pago ate o ultimo dia util do mes seguinte via DARF codigo 6015.""",
            "categoria": "imposto_renda",
            "fonte": "Receita Federal"
        },
        {
            "texto": """Imposto de Renda sobre FIIs (Fundos Imobiliarios): Rendimentos mensais de FIIs sao isentos de IR para pessoa fisica,
            desde que o fundo tenha no minimo 50 cotistas, seja negociado em bolsa e o investidor tenha menos de 10% das cotas.
            Ganho de capital na venda de cotas tem aliquota de 20%, sem isencao.""",
            "categoria": "imposto_renda",
            "fonte": "Receita Federal"
        },
        {
            "texto": """Imposto de Renda sobre Renda Fixa: CDB, LC e outros titulos privados seguem tabela regressiva:
            22,5% ate 180 dias, 20% de 181 a 360 dias, 17,5% de 361 a 720 dias, e 15% acima de 720 dias.
            O imposto e retido na fonte automaticamente no resgate ou vencimento.""",
            "categoria": "imposto_renda",
            "fonte": "Receita Federal"
        },
        {
            "texto": """Isencao de IR para LCI e LCA: Letras de Credito Imobiliario (LCI) e Letras de Credito do Agronegocio (LCA)
            sao isentas de Imposto de Renda para pessoa fisica. Essa isencao torna o rendimento liquido mais atrativo
            comparado ao CDB, especialmente em prazos menores.""",
            "categoria": "imposto_renda",
            "fonte": "Receita Federal"
        },
        {
            "texto": """Compensacao de Prejuizos em Renda Variavel: Prejuizos em operacoes de renda variavel podem ser compensados
            com lucros futuros, mas day trade so compensa com day trade e swing trade so compensa com swing trade.
            O prejuizo nao tem prazo de validade para compensacao.""",
            "categoria": "imposto_renda",
            "fonte": "Receita Federal"
        },
        {
            "texto": """Come-cotas em Fundos de Investimento: Fundos de investimento sofrem antecipacao de IR semestral (come-cotas)
            em maio e novembro. Fundos de curto prazo: 20%, fundos de longo prazo: 15%.
            No resgate, paga-se a diferenca ate a aliquota correspondente ao prazo.""",
            "categoria": "imposto_renda",
            "fonte": "Receita Federal"
        },
        {
            "texto": """Declaracao de Investimentos no IR Anual: Todos os investimentos devem ser declarados na ficha de Bens e Direitos.
            Acoes pelo custo de aquisicao, FIIs pelo valor das cotas, renda fixa pelo saldo em 31/12.
            Rendimentos isentos devem ser informados na ficha correspondente.""",
            "categoria": "imposto_renda",
            "fonte": "Receita Federal"
        }
    ]


def get_conhecimentos_investimentos():
    """General investment knowledge."""
    return [
        {
            "texto": """CDB (Certificado de Deposito Bancario): Titulo de renda fixa emitido por bancos.
            Pode ser prefixado, pos-fixado (CDI) ou hibrido (IPCA+).
            Protegido pelo FGC ate R$ 250.000 por CPF e instituicao (limite total de R$ 1 milhao).
            Ideal para reserva de emergencia quando com liquidez diaria.""",
            "categoria": "renda_fixa",
            "fonte": "Banco Central"
        },
        {
            "texto": """LCI (Letra de Credito Imobiliario): Titulo de renda fixa emitido por bancos, lastreado em creditos imobiliarios.
            Isento de IR para pessoa fisica. Protegido pelo FGC ate R$ 250.000.
            Geralmente exige prazo minimo de carencia de 90 dias.
            Rendimento costuma ser de 85-100% do CDI, mas liquido pode superar CDB.""",
            "categoria": "renda_fixa",
            "fonte": "Banco Central"
        },
        {
            "texto": """LCA (Letra de Credito do Agronegocio): Similar a LCI, mas lastreada em creditos do agronegocio.
            Tambem isenta de IR para pessoa fisica e protegida pelo FGC.
            Boa opcao para diversificar dentro da renda fixa isenta.
            Verificar sempre o rating do banco emissor para avaliar o risco.""",
            "categoria": "renda_fixa",
            "fonte": "Banco Central"
        },
        {
            "texto": """Tesouro Selic (LFT): Titulo publico federal atrelado a taxa Selic.
            Considerado o investimento mais seguro do Brasil.
            Ideal para reserva de emergencia pela liquidez diaria (D+1) e baixa volatilidade.
            Taxa de custodia de 0,20% ao ano sobre o valor que exceder R$ 10.000.""",
            "categoria": "tesouro_direto",
            "fonte": "Tesouro Nacional"
        },
        {
            "texto": """Tesouro IPCA+ (NTN-B Principal): Titulo publico que paga inflacao (IPCA) mais uma taxa prefixada.
            Ideal para objetivos de longo prazo como aposentadoria.
            Protege o poder de compra. Pode ter alta volatilidade se vendido antes do vencimento.
            Nao paga cupons semestrais (reaplicacao automatica).""",
            "categoria": "tesouro_direto",
            "fonte": "Tesouro Nacional"
        },
        {
            "texto": """Tesouro Prefixado (LTN): Titulo publico com taxa fixa definida na compra.
            Voce sabe exatamente quanto recebera no vencimento.
            Risco de marcacao a mercado se vender antes.
            Indicado quando ha expectativa de queda nos juros.""",
            "categoria": "tesouro_direto",
            "fonte": "Tesouro Nacional"
        },
        {
            "texto": """FIIs (Fundos Imobiliarios): Fundos que investem em imoveis ou titulos imobiliarios.
            Tipos principais: tijolo (imoveis fisicos), papel (CRIs/LCIs), hibridos e FOFs (fundos de fundos).
            Rendimentos mensais geralmente isentos de IR.
            Indicadores importantes: P/VP, dividend yield, vacancia, qualidade dos imoveis e inquilinos.""",
            "categoria": "fiis",
            "fonte": "B3"
        },
        {
            "texto": """Diversificacao de Carteira: Principio fundamental para reduzir riscos.
            Nao colocar todos os ovos na mesma cesta.
            Diversificar entre classes de ativos (renda fixa, variavel, imoveis), setores, e geografias.
            Correlacao negativa entre ativos ajuda a suavizar volatilidade.""",
            "categoria": "investimentos",
            "fonte": "CVM"
        },
        {
            "texto": """Perfis de Investidor: Conservador (prioriza seguranca, aceita menor rentabilidade),
            Moderado (equilibrio entre seguranca e rentabilidade),
            Arrojado/Agressivo (aceita maior risco buscando maior retorno).
            O perfil deve considerar objetivo, prazo e tolerancia a perdas.""",
            "categoria": "investimentos",
            "fonte": "CVM"
        }
    ]


def get_conhecimentos_iof():
    """Knowledge about IOF (Financial Operations Tax)."""
    return [
        {
            "texto": """IOF em Renda Fixa: Incide sobre rendimentos de aplicacoes com resgate em ate 30 dias.
            Tabela regressiva: 96% no dia 1, caindo ate 0% no dia 30.
            A partir do 30 dia, nao ha IOF.
            Aplica-se a CDB, Tesouro Direto, fundos de renda fixa e similares.""",
            "categoria": "iof",
            "fonte": "Receita Federal"
        },
        {
            "texto": """IOF em Operacoes de Cambio: Para remessas ao exterior, aliquota de 0,38% para a maioria das operacoes.
            Compra de moeda em especie: 1,1%.
            Cartao de credito internacional: 4,38% (IOF + spread cambial).
            Investimentos no exterior via corretora brasileira seguem regras especificas.""",
            "categoria": "iof",
            "fonte": "Receita Federal"
        },
        {
            "texto": """IOF em Emprestimos: Operacoes de credito tem IOF de 0,38% mais adicional diario de 0,0082% (limitado a 3% no total).
            Cheque especial e rotativo de cartao tambem incidem IOF.
            Financiamentos imobiliarios tem IOF reduzido ou zerado dependendo do programa.""",
            "categoria": "iof",
            "fonte": "Receita Federal"
        }
    ]


def get_conhecimentos_isencoes():
    """Knowledge about tax exemptions."""
    return [
        {
            "texto": """Isencao R$ 20.000 em Acoes: Vendas de acoes ate R$ 20.000 por mes sao isentas de IR em operacoes comuns (swing trade).
            Considera-se o valor total de vendas, nao o lucro.
            Day trade nao tem essa isencao.
            FIIs e ETFs tambem nao se beneficiam dessa isencao.""",
            "categoria": "isencoes",
            "fonte": "Receita Federal"
        },
        {
            "texto": """Isencao em LCI, LCA e CRI/CRA: Todos esses titulos sao isentos de IR para pessoa fisica.
            LCI e LCA ainda contam com protecao do FGC.
            CRI e CRA nao tem protecao do FGC (maior risco).
            Comparar sempre o rendimento liquido com outros produtos tributados.""",
            "categoria": "isencoes",
            "fonte": "Receita Federal"
        },
        {
            "texto": """Isencao de Dividendos de FIIs: Dividendos de FIIs sao isentos de IR se:
            fundo tiver pelo menos 50 cotistas, cotas negociadas em bolsa,
            e investidor possuir menos de 10% das cotas.
            Ganho de capital na venda das cotas e tributado em 20%.""",
            "categoria": "isencoes",
            "fonte": "Receita Federal"
        },
        {
            "texto": """Debentures Incentivadas (Lei 12.431): Debentures de infraestrutura sao isentas de IR para pessoa fisica.
            Financiam projetos de infraestrutura no Brasil.
            Nao tem protecao do FGC. Avaliar rating de credito do emissor.
            Geralmente oferecem taxas atrativas (IPCA+ ou % do CDI).""",
            "categoria": "isencoes",
            "fonte": "CVM"
        }
    ]


def get_conhecimentos_planejamento():
    """Financial planning best practices."""
    return [
        {
            "texto": """Reserva de Emergencia: Guardar de 6 a 12 meses de despesas mensais em investimentos de alta liquidez e baixo risco.
            Opcoes ideais: Tesouro Selic, CDB com liquidez diaria, ou fundo DI taxa zero.
            Nao use essa reserva para investir em renda variavel.
            Reavaliar periodicamente se o valor esta adequado.""",
            "categoria": "planejamento",
            "fonte": "Planejamento Financeiro"
        },
        {
            "texto": """Regra 50-30-20 para Orcamento: 50% da renda para necessidades (moradia, alimentacao, saude),
            30% para desejos (lazer, hobbies), 20% para investimentos e pagamento de dividas.
            Adaptar conforme realidade pessoal. O importante e gastar menos do que ganha.""",
            "categoria": "planejamento",
            "fonte": "Planejamento Financeiro"
        },
        {
            "texto": """Aportes Mensais (DCA): Investir valores fixos mensalmente (Dollar Cost Averaging) reduz o risco de timing.
            Voce compra mais quando esta barato e menos quando esta caro.
            Disciplina de aportes regulares e mais importante que tentar acertar o momento.""",
            "categoria": "planejamento",
            "fonte": "Estrategias de Investimento"
        },
        {
            "texto": """Planejamento para Aposentadoria: Comece cedo, juros compostos fazem milagres no longo prazo.
            Considere Tesouro IPCA+ para protecao contra inflacao.
            Previdencia privada (PGBL) pode trazer beneficio fiscal se voce faz declaracao completa.
            Diversifique entre renda fixa e variavel conforme sua idade e perfil.""",
            "categoria": "planejamento",
            "fonte": "Planejamento Financeiro"
        },
        {
            "texto": """Organizacao Financeira: Anote todas as receitas e despesas. Use aplicativos ou planilhas.
            Identifique gastos desnecessarios e elimine-os.
            Defina metas claras de curto, medio e longo prazo.
            Revise seu orcamento mensalmente.""",
            "categoria": "planejamento",
            "fonte": "Planejamento Financeiro"
        },
        {
            "texto": """Objetivo de 1 Milhao: Para alcancar R$ 1 milhao, defina prazo e rentabilidade esperada.
            Exemplo: investindo R$ 2.000/mes a 10% ao ano, leva cerca de 20 anos.
            A 15% ao ano, aproximadamente 15 anos.
            Quanto antes comecar e maior o aporte, mais rapido chega.""",
            "categoria": "planejamento",
            "fonte": "Calculadora Financeira"
        },
        {
            "texto": """Eliminacao de Dividas: Priorize quitar dividas com juros altos (cartao, cheque especial).
            Renegociar dividas pode reduzir juros significativamente.
            Evite fazer novas dividas para pagar antigas.
            Credito consignado tem juros menores, mas compromete renda futura.""",
            "categoria": "planejamento",
            "fonte": "Educacao Financeira"
        }
    ]


def get_conhecimentos_mercado_brasileiro():
    """Knowledge about Brazilian market specifics."""
    return [
        {
            "texto": """Horario de Funcionamento da B3: Pregao regular das 10h as 17h (horario de Brasilia).
            After market das 17h30 as 18h.
            Pre-abertura das 9h45 as 10h.
            Horario de verao pode alterar em 1 hora. Feriados nacionais nao ha pregao.""",
            "categoria": "mercado_brasileiro",
            "fonte": "B3"
        },
        {
            "texto": """Taxa Selic: Taxa basica de juros da economia brasileira, definida pelo COPOM a cada 45 dias.
            Referencia para emprestimos e investimentos.
            Quando Selic sobe, renda fixa fica mais atrativa.
            Quando Selic cai, renda variavel tende a se beneficiar.""",
            "categoria": "mercado_brasileiro",
            "fonte": "Banco Central"
        },
        {
            "texto": """CDI (Certificado de Deposito Interfinanceiro): Taxa de emprestimos entre bancos, muito proxima da Selic.
            Referencia para remuneracao de CDB, LCI, LCA e fundos DI.
            Investimento que rende 100% do CDI acompanha a taxa basica de juros.""",
            "categoria": "mercado_brasileiro",
            "fonte": "B3"
        },
        {
            "texto": """IPCA (Indice de Precos ao Consumidor Amplo): Principal indice de inflacao do Brasil, medido pelo IBGE.
            Corrige investimentos como Tesouro IPCA+, alguns CDBs e debentures.
            Importante para avaliar rentabilidade real (descontada da inflacao).""",
            "categoria": "mercado_brasileiro",
            "fonte": "IBGE"
        },
        {
            "texto": """FGC (Fundo Garantidor de Creditos): Protege depositos e investimentos em instituicoes financeiras.
            Limite de R$ 250.000 por CPF e instituicao.
            Teto global de R$ 1 milhao a cada 4 anos.
            Cobre CDB, LCI, LCA, LC, poupanca. Nao cobre fundos, acoes, FIIs.""",
            "categoria": "mercado_brasileiro",
            "fonte": "FGC"
        },
        {
            "texto": """Ibovespa: Principal indice de acoes da bolsa brasileira.
            Composto pelas acoes mais negociadas, revisado a cada 4 meses.
            Referencia para fundos de acoes e ETFs como BOVA11.
            Nao e possivel investir diretamente no indice, apenas via ETF ou fundos.""",
            "categoria": "mercado_brasileiro",
            "fonte": "B3"
        }
    ]


def get_conhecimentos_previdencia():
    """Knowledge about private pension."""
    return [
        {
            "texto": """PGBL (Plano Gerador de Beneficio Livre): Permite deduzir contribuicoes da base de calculo do IR ate 12% da renda bruta anual.
            Ideal para quem faz declaracao completa do IR.
            No resgate, paga IR sobre o valor total (principal + rendimentos).
            Indicado para objetivos de longo prazo (aposentadoria).""",
            "categoria": "previdencia",
            "fonte": "Susep"
        },
        {
            "texto": """VGBL (Vida Gerador de Beneficio Livre): Nao permite deducao no IR das contribuicoes.
            No resgate, paga IR apenas sobre os rendimentos.
            Ideal para quem faz declaracao simplificada ou ja usa os 12% do PGBL.
            Bom para planejamento sucessorio (nao entra em inventario).""",
            "categoria": "previdencia",
            "fonte": "Susep"
        },
        {
            "texto": """Tabela Regressiva vs Progressiva: Regressiva: comeca em 35% e cai ate 10% em 10 anos. Ideal para longo prazo.
            Progressiva: segue tabela do IR (0% a 27,5%). Pode ser melhor para resgates parciais.
            Escolha e feita no inicio e nao pode ser alterada.""",
            "categoria": "previdencia",
            "fonte": "Susep"
        },
        {
            "texto": """Taxas de Previdencia: Atencao a taxa de administracao (ideal abaixo de 1% ao ano)
            e taxa de carregamento (ideal 0%, incide sobre aportes).
            Portabilidade permite trocar de plano sem pagar IR.
            Compare sempre custos entre instituicoes.""",
            "categoria": "previdencia",
            "fonte": "Susep"
        }
    ]


def populate_knowledge_base():
    """Populate the knowledge base with all curated content."""
    print("Inicializando base de conhecimento financeiro...")

    # Initialize knowledge base
    kb = FinancialKnowledgeBase()

    # Get all knowledge sets
    conhecimentos = []
    conhecimentos.extend(get_conhecimentos_imposto_renda())
    conhecimentos.extend(get_conhecimentos_investimentos())
    conhecimentos.extend(get_conhecimentos_iof())
    conhecimentos.extend(get_conhecimentos_isencoes())
    conhecimentos.extend(get_conhecimentos_planejamento())
    conhecimentos.extend(get_conhecimentos_mercado_brasileiro())
    conhecimentos.extend(get_conhecimentos_previdencia())

    print(f"Total de documentos a inserir: {len(conhecimentos)}")

    # Insert each document
    sucesso = 0
    falhas = 0
    duplicados = 0

    for doc in conhecimentos:
        resultado = kb.adicionar_conhecimento(
            texto=doc["texto"],
            categoria=doc["categoria"],
            fonte=doc["fonte"]
        )

        if resultado["success"]:
            sucesso += 1
            print(f"[OK] {doc['categoria']}: {doc['texto'][:50]}...")
        elif "ja existe" in resultado.get("error", ""):
            duplicados += 1
            print(f"[SKIP] Duplicado: {doc['texto'][:50]}...")
        else:
            falhas += 1
            print(f"[ERRO] {resultado.get('error')}: {doc['texto'][:50]}...")

    # Persist the database
    kb.persist()

    # Print summary
    print("\n" + "=" * 50)
    print("RESUMO DA INICIALIZACAO")
    print("=" * 50)
    print(f"Documentos inseridos: {sucesso}")
    print(f"Documentos duplicados (ignorados): {duplicados}")
    print(f"Falhas: {falhas}")
    print(f"Total na base: {kb.collection.count()}")

    # Show statistics
    stats = kb.obter_estatisticas()
    print("\nEstatisticas por categoria:")
    for cat in stats["detalhes_categorias"]:
        if cat["documentos"] > 0:
            print(f"  - {cat['categoria']}: {cat['documentos']} documentos")

    print("\nBase de conhecimento inicializada com sucesso!")
    return kb


if __name__ == "__main__":
    populate_knowledge_base()

from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from . import investments_bp
from models import Investimento
from database import db
from services import InvestmentAnalyzer, ClaudeInvestmentAdvisor

analyzer = InvestmentAnalyzer()
advisor = ClaudeInvestmentAdvisor()

@investments_bp.route('/', methods=['GET'])
@jwt_required()
def get_investments():
    """Lista todos os investimentos do usuario"""
    user_id = int(get_jwt_identity())
    investimentos = Investimento.query.filter_by(usuario_id=user_id).all()

    return jsonify([inv.to_dict() for inv in investimentos])

@investments_bp.route('/', methods=['POST'])
@jwt_required()
def create_investment():
    """Cria novo investimento"""
    user_id = int(get_jwt_identity())
    data = request.get_json()

    required = ['tipo', 'ticker', 'nome', 'valor_investido', 'quantidade_cotas', 'preco_medio']
    for field in required:
        if field not in data:
            return jsonify({"error": f"Campo {field} e obrigatorio"}), 400

    # Buscar preco atual
    cotacao = analyzer.buscar_cotacao(data['ticker'])

    investimento = Investimento(
        tipo=data['tipo'],
        ticker=data['ticker'].upper(),
        nome=data['nome'],
        valor_investido=data['valor_investido'],
        quantidade_cotas=data['quantidade_cotas'],
        preco_medio=data['preco_medio'],
        preco_atual=cotacao.get('preco', data['preco_medio']),
        dividendos_recebidos=data.get('dividendos_recebidos', 0),
        dividendo_yield=data.get('dividendo_yield', 0),
        data_compra=datetime.fromisoformat(data['data_compra']) if data.get('data_compra') else datetime.now(),
        usuario_id=user_id
    )

    db.session.add(investimento)
    db.session.commit()

    return jsonify(investimento.to_dict()), 201

@investments_bp.route('/<int:id>', methods=['PUT'])
@jwt_required()
def update_investment(id):
    """Atualiza investimento"""
    user_id = int(get_jwt_identity())
    investimento = Investimento.query.filter_by(id=id, usuario_id=user_id).first()

    if not investimento:
        return jsonify({"error": "Investimento nao encontrado"}), 404

    data = request.get_json()

    for field in ['tipo', 'ticker', 'nome', 'valor_investido', 'quantidade_cotas', 'preco_medio', 'preco_atual', 'dividendos_recebidos', 'dividendo_yield']:
        if field in data:
            setattr(investimento, field, data[field])

    db.session.commit()

    return jsonify(investimento.to_dict())

@investments_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_investment(id):
    """Remove investimento"""
    user_id = int(get_jwt_identity())
    investimento = Investimento.query.filter_by(id=id, usuario_id=user_id).first()

    if not investimento:
        return jsonify({"error": "Investimento nao encontrado"}), 404

    db.session.delete(investimento)
    db.session.commit()

    return jsonify({"message": "Investimento removido com sucesso"})

@investments_bp.route('/cotacao/<ticker>', methods=['GET'])
@jwt_required()
def get_cotacao(ticker):
    """Busca cotacao atual de um ativo"""
    cotacao = analyzer.buscar_cotacao(ticker)
    return jsonify(cotacao)

@investments_bp.route('/historico/<ticker>', methods=['GET'])
@jwt_required()
def get_historico(ticker):
    """Busca historico de um ativo"""
    periodo = request.args.get('periodo', '1mo')
    historico = analyzer.buscar_historico(ticker, periodo)
    return jsonify(historico)

@investments_bp.route('/analise-carteira', methods=['GET'])
@jwt_required()
def get_analise_carteira():
    """Analisa a carteira do usuario"""
    user_id = int(get_jwt_identity())
    investimentos = Investimento.query.filter_by(usuario_id=user_id).all()

    carteira = [inv.to_dict() for inv in investimentos]
    analise = analyzer.analisar_carteira(carteira)

    return jsonify(analise)

@investments_bp.route('/atualizar-cotacoes', methods=['POST'])
@jwt_required()
def atualizar_cotacoes():
    """Atualiza cotacoes de todos os ativos"""
    user_id = int(get_jwt_identity())
    investimentos = Investimento.query.filter_by(usuario_id=user_id).all()

    atualizados = 0
    for inv in investimentos:
        cotacao = analyzer.buscar_cotacao(inv.ticker)
        if cotacao.get('preco'):
            inv.preco_atual = cotacao['preco']
            atualizados += 1

    db.session.commit()

    return jsonify({
        "message": f"{atualizados} investimentos atualizados",
        "total": len(investimentos)
    })

@investments_bp.route('/analise-ia/<int:id>', methods=['GET'])
@jwt_required()
def get_analise_ia(id):
    """Obtem analise da IA para um investimento"""
    user_id = int(get_jwt_identity())
    investimento = Investimento.query.filter_by(id=id, usuario_id=user_id).first()

    if not investimento:
        return jsonify({"error": "Investimento nao encontrado"}), 404

    cotacao = analyzer.buscar_cotacao(investimento.ticker)
    analise = advisor.analisar_investimento(investimento.ticker, {
        "preco_atual": cotacao.get('preco'),
        "variacao": cotacao.get('variacao'),
        "preco_medio_compra": investimento.preco_medio,
        "quantidade": investimento.quantidade_cotas,
        "dividend_yield": investimento.dividendo_yield
    })

    # Salvar analise no banco
    investimento.recomendacao_ia = analise.get('recomendacao')
    investimento.analise_ia = analise.get('analise')
    db.session.commit()

    return jsonify(analise)

@investments_bp.route('/sugestoes', methods=['GET'])
@jwt_required()
def get_sugestoes():
    """Obtem sugestoes de investimentos da IA"""
    perfil = request.args.get('perfil', 'moderado')
    valor = float(request.args.get('valor', 10000))

    sugestoes = advisor.buscar_melhores_investimentos(perfil, valor)
    return jsonify(sugestoes)

@investments_bp.route('/carteira-ideal', methods=['POST'])
@jwt_required()
def get_carteira_ideal():
    """Obtem carteira ideal baseada em objetivos"""
    data = request.get_json()

    patrimonio = data.get('patrimonio', 100000)
    objetivos = data.get('objetivos', {
        "horizonte": "longo_prazo",
        "risco": "moderado",
        "objetivo": "independencia_financeira"
    })

    carteira = advisor.calcular_carteira_ideal(patrimonio, objetivos)
    return jsonify(carteira)


# ============= INVESTIMENTO INTELIGENTE AUTOMATICO =============

from models import ConfiguracaoInvestimento, RecomendacaoInvestimento, Receita, Despesa
from sqlalchemy import func, extract
from services import MercadoPagoMonitor

@investments_bp.route('/configuracao', methods=['GET'])
@jwt_required()
def get_configuracao():
    """Obtem configuracao de investimento automatico"""
    user_id = int(get_jwt_identity())
    config = ConfiguracaoInvestimento.query.filter_by(usuario_id=user_id).first()

    if not config:
        # Criar configuracao padrao
        config = ConfiguracaoInvestimento(
            usuario_id=user_id,
            percentual_separar=10.0,
            perfil_risco="moderado",
            investir_automatico=False,
            valor_minimo_investir=100.0
        )
        db.session.add(config)
        db.session.commit()

    return jsonify(config.to_dict())


@investments_bp.route('/configuracao', methods=['PUT'])
@jwt_required()
def atualizar_configuracao():
    """Atualiza configuracao de investimento automatico"""
    user_id = int(get_jwt_identity())
    data = request.get_json()

    config = ConfiguracaoInvestimento.query.filter_by(usuario_id=user_id).first()

    if not config:
        config = ConfiguracaoInvestimento(usuario_id=user_id)
        db.session.add(config)

    if 'percentual_separar' in data:
        config.percentual_separar = min(100, max(0, data['percentual_separar']))
    if 'perfil_risco' in data and data['perfil_risco'] in ['conservador', 'moderado', 'arrojado']:
        config.perfil_risco = data['perfil_risco']
    if 'investir_automatico' in data:
        config.investir_automatico = data['investir_automatico']
    if 'valor_minimo_investir' in data:
        config.valor_minimo_investir = max(0, data['valor_minimo_investir'])

    db.session.commit()

    return jsonify(config.to_dict())


@investments_bp.route('/saldo-disponivel', methods=['GET'])
@jwt_required()
def calcular_saldo_disponivel():
    """Calcula saldo positivo e quanto separar para investimentos"""
    user_id = int(get_jwt_identity())
    mes = datetime.now().month
    ano = datetime.now().year

    # Receitas do mes
    total_receitas = db.session.query(func.sum(Receita.valor_bruto)).filter(
        Receita.usuario_id == user_id,
        extract('month', Receita.data_inicio) == mes,
        extract('year', Receita.data_inicio) == ano
    ).scalar() or 0

    # Despesas do mes
    total_despesas = db.session.query(func.sum(Despesa.valor)).filter(
        Despesa.usuario_id == user_id,
        extract('month', Despesa.data) == mes,
        extract('year', Despesa.data) == ano
    ).scalar() or 0

    # Saldo Mercado Pago
    mp = MercadoPagoMonitor()
    saldo_mp = mp.obter_saldo()

    # Saldo total
    saldo_interno = total_receitas - total_despesas
    saldo_mp_disponivel = saldo_mp.get('disponivel', 0)
    saldo_total = saldo_interno + saldo_mp_disponivel

    # Configuracao de investimento
    config = ConfiguracaoInvestimento.query.filter_by(usuario_id=user_id).first()
    percentual = config.percentual_separar if config else 10.0
    valor_minimo = config.valor_minimo_investir if config else 100.0

    # Calcular quanto separar
    valor_separar = 0
    if saldo_total > 0:
        valor_separar = saldo_total * (percentual / 100)
        if valor_separar < valor_minimo:
            valor_separar = 0  # Nao separar se for menor que o minimo

    return jsonify({
        "receitas_mes": total_receitas,
        "despesas_mes": total_despesas,
        "saldo_interno": saldo_interno,
        "saldo_mercadopago": saldo_mp_disponivel,
        "saldo_total": saldo_total,
        "percentual_investir": percentual,
        "valor_minimo": valor_minimo,
        "valor_disponivel_investir": valor_separar,
        "pode_investir": valor_separar >= valor_minimo
    })


@investments_bp.route('/recomendacoes-inteligentes', methods=['GET'])
@jwt_required()
def gerar_recomendacoes():
    """Gera recomendacoes de investimento com fontes e noticias"""
    user_id = int(get_jwt_identity())

    # Buscar configuracao
    config = ConfiguracaoInvestimento.query.filter_by(usuario_id=user_id).first()
    perfil = config.perfil_risco if config else "moderado"

    # Calcular valor disponivel
    mes = datetime.now().month
    ano = datetime.now().year

    total_receitas = db.session.query(func.sum(Receita.valor_bruto)).filter(
        Receita.usuario_id == user_id,
        extract('month', Receita.data_inicio) == mes,
        extract('year', Receita.data_inicio) == ano
    ).scalar() or 0

    total_despesas = db.session.query(func.sum(Despesa.valor)).filter(
        Despesa.usuario_id == user_id,
        extract('month', Despesa.data) == mes,
        extract('year', Despesa.data) == ano
    ).scalar() or 0

    mp = MercadoPagoMonitor()
    saldo_mp = mp.obter_saldo()

    saldo_total = (total_receitas - total_despesas) + saldo_mp.get('disponivel', 0)
    percentual = config.percentual_separar if config else 10.0
    valor_investir = saldo_total * (percentual / 100) if saldo_total > 0 else 0

    if valor_investir < 100:
        return jsonify({
            "message": "Saldo insuficiente para investir",
            "saldo_total": saldo_total,
            "valor_minimo": 100,
            "recomendacoes": []
        })

    # Gerar recomendacoes baseadas no perfil
    recomendacoes = _gerar_recomendacoes_por_perfil(perfil, valor_investir)

    # Salvar recomendacoes no banco
    for rec in recomendacoes:
        nova_rec = RecomendacaoInvestimento(
            usuario_id=user_id,
            ticker=rec['ticker'],
            nome=rec['nome'],
            tipo=rec['tipo'],
            valor_sugerido=rec['valor_sugerido'],
            percentual_carteira=rec['percentual'],
            rendimento_esperado=rec['rendimento_esperado'],
            risco=rec['risco'],
            justificativa=rec['justificativa'],
            fonte_noticia=rec['fonte_noticia'],
            link_fonte=rec['link_fonte'],
            data_noticia=datetime.now()
        )
        db.session.add(nova_rec)

    db.session.commit()

    return jsonify({
        "saldo_total": saldo_total,
        "valor_disponivel": valor_investir,
        "perfil_risco": perfil,
        "recomendacoes": recomendacoes
    })


def _gerar_recomendacoes_por_perfil(perfil: str, valor: float) -> list:
    """Gera lista de recomendacoes baseadas no perfil de risco"""

    # Distribuicao por perfil
    distribuicoes = {
        "conservador": {
            "renda_fixa": 60,
            "fiis": 25,
            "acoes": 15
        },
        "moderado": {
            "renda_fixa": 40,
            "fiis": 30,
            "acoes": 30
        },
        "arrojado": {
            "renda_fixa": 20,
            "fiis": 30,
            "acoes": 50
        }
    }

    dist = distribuicoes.get(perfil, distribuicoes["moderado"])

    # Ativos recomendados com fontes
    ativos = [
        # Renda Fixa
        {
            "ticker": "SELIC2029",
            "nome": "Tesouro Selic 2029",
            "tipo": "RENDA_FIXA",
            "risco": "baixo",
            "rendimento_esperado": 11.25,
            "justificativa": "Investimento mais seguro do Brasil, atrelado a taxa Selic. Ideal para reserva de emergencia e perfil conservador.",
            "fonte_noticia": "Tesouro Nacional - Taxa Selic atual em 11,25% a.a.",
            "link_fonte": "https://www.tesourodireto.com.br/titulos/precos-e-taxas.htm",
            "categoria": "renda_fixa"
        },
        {
            "ticker": "IPCA2035",
            "nome": "Tesouro IPCA+ 2035",
            "tipo": "RENDA_FIXA",
            "risco": "baixo",
            "rendimento_esperado": 6.5,
            "justificativa": "Protege contra inflacao, ideal para objetivos de longo prazo como aposentadoria.",
            "fonte_noticia": "Tesouro Nacional - IPCA+ com taxa real de 6,5% a.a.",
            "link_fonte": "https://www.tesourodireto.com.br/titulos/precos-e-taxas.htm",
            "categoria": "renda_fixa"
        },
        # FIIs
        {
            "ticker": "HGLG11",
            "nome": "CSHG Logistica FII",
            "tipo": "FII",
            "risco": "moderado",
            "rendimento_esperado": 9.2,
            "justificativa": "FII de logistica com imoveis bem localizados e contratos longos. Dividend yield atrativo.",
            "fonte_noticia": "InfoMoney - FIIs de logistica seguem resilientes em 2024",
            "link_fonte": "https://www.infomoney.com.br/onde-investir/fiis/",
            "categoria": "fiis"
        },
        {
            "ticker": "XPLG11",
            "nome": "XP Log FII",
            "tipo": "FII",
            "risco": "moderado",
            "rendimento_esperado": 8.8,
            "justificativa": "FII de galoes logisticos com boa diversificacao de inquilinos.",
            "fonte_noticia": "Valor Economico - Setor logistico mantem demanda aquecida",
            "link_fonte": "https://valor.globo.com/financas/",
            "categoria": "fiis"
        },
        {
            "ticker": "MXRF11",
            "nome": "Maxi Renda FII",
            "tipo": "FII",
            "risco": "moderado",
            "rendimento_esperado": 10.5,
            "justificativa": "FII de papel com CRIs diversificados, bom para renda mensal.",
            "fonte_noticia": "B3 - FIIs de papel com rendimentos consistentes",
            "link_fonte": "https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/fundos-de-investimentos/fii/",
            "categoria": "fiis"
        },
        # Acoes
        {
            "ticker": "ITUB4",
            "nome": "Itau Unibanco PN",
            "tipo": "ACAO",
            "risco": "moderado",
            "rendimento_esperado": 15.0,
            "justificativa": "Maior banco privado do Brasil, historico solido de dividendos e crescimento.",
            "fonte_noticia": "Exame - Itau registra lucro recorde no trimestre",
            "link_fonte": "https://exame.com/invest/",
            "categoria": "acoes"
        },
        {
            "ticker": "WEGE3",
            "nome": "WEG ON",
            "tipo": "ACAO",
            "risco": "moderado",
            "rendimento_esperado": 18.0,
            "justificativa": "Empresa de tecnologia industrial com expansao global e forte geracao de caixa.",
            "fonte_noticia": "Bloomberg - WEG expande operacoes internacionais",
            "link_fonte": "https://www.bloomberg.com.br/",
            "categoria": "acoes"
        },
        {
            "ticker": "VALE3",
            "nome": "Vale ON",
            "tipo": "ACAO",
            "risco": "alto",
            "rendimento_esperado": 12.0,
            "justificativa": "Maior produtora de minerio de ferro do mundo, dividendos expressivos.",
            "fonte_noticia": "Reuters - Demanda por minerio de ferro segue forte na Asia",
            "link_fonte": "https://www.reuters.com/markets/commodities/",
            "categoria": "acoes"
        }
    ]

    # Selecionar ativos baseado na distribuicao
    recomendacoes = []

    for categoria, percentual in dist.items():
        valor_categoria = valor * (percentual / 100)
        ativos_categoria = [a for a in ativos if a['categoria'] == categoria]

        # Dividir valor entre ativos da categoria
        if ativos_categoria:
            valor_por_ativo = valor_categoria / len(ativos_categoria)

            for ativo in ativos_categoria:
                recomendacoes.append({
                    "ticker": ativo['ticker'],
                    "nome": ativo['nome'],
                    "tipo": ativo['tipo'],
                    "valor_sugerido": round(valor_por_ativo, 2),
                    "percentual": round(valor_por_ativo / valor * 100, 2),
                    "rendimento_esperado": ativo['rendimento_esperado'],
                    "risco": ativo['risco'],
                    "justificativa": ativo['justificativa'],
                    "fonte_noticia": ativo['fonte_noticia'],
                    "link_fonte": ativo['link_fonte']
                })

    return recomendacoes


@investments_bp.route('/recomendacoes', methods=['GET'])
@jwt_required()
def listar_recomendacoes():
    """Lista historico de recomendacoes"""
    user_id = int(get_jwt_identity())
    status = request.args.get('status')

    query = RecomendacaoInvestimento.query.filter_by(usuario_id=user_id)

    if status:
        query = query.filter_by(status=status)

    recomendacoes = query.order_by(RecomendacaoInvestimento.created_at.desc()).all()

    return jsonify([r.to_dict() for r in recomendacoes])


@investments_bp.route('/recomendacoes/<int:id>/aceitar', methods=['POST'])
@jwt_required()
def aceitar_recomendacao(id):
    """Aceita uma recomendacao e cria o investimento"""
    user_id = int(get_jwt_identity())
    rec = RecomendacaoInvestimento.query.filter_by(id=id, usuario_id=user_id).first()

    if not rec:
        return jsonify({"error": "Recomendacao nao encontrada"}), 404

    # Criar investimento baseado na recomendacao
    investimento = Investimento(
        tipo=rec.tipo,
        ticker=rec.ticker,
        nome=rec.nome,
        valor_investido=rec.valor_sugerido,
        quantidade_cotas=1,  # Simplificado
        preco_medio=rec.valor_sugerido,
        preco_atual=rec.valor_sugerido,
        data_compra=datetime.now(),
        usuario_id=user_id
    )

    db.session.add(investimento)
    rec.status = 'aceita'
    db.session.commit()

    return jsonify({
        "message": "Investimento criado com sucesso",
        "investimento": investimento.to_dict()
    })

from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from . import claude_ai_bp
from services import ClaudeInvestmentAdvisor
from models import Investimento, Despesa, Receita
from database import db

advisor = ClaudeInvestmentAdvisor()

@claude_ai_bp.route('/analisar', methods=['POST'])
@jwt_required()
def analisar_investimento():
    """Analisa um investimento com IA"""
    data = request.get_json()

    ticker = data.get('ticker')
    dados_mercado = data.get('dados_mercado', {})

    if not ticker:
        return jsonify({"error": "Ticker e obrigatorio"}), 400

    analise = advisor.analisar_investimento(ticker, dados_mercado)

    return jsonify(analise)

@claude_ai_bp.route('/sugestoes', methods=['GET'])
@jwt_required()
def get_sugestoes():
    """Busca sugestoes de investimento"""
    perfil = request.args.get('perfil', 'moderado')
    valor = request.args.get('valor', 10000, type=float)

    sugestoes = advisor.buscar_melhores_investimentos(perfil, valor)

    return jsonify(sugestoes)

@claude_ai_bp.route('/carteira-ideal', methods=['POST'])
@jwt_required()
def get_carteira_ideal():
    """Monta carteira ideal"""
    data = request.get_json()

    patrimonio = data.get('patrimonio', 100000)
    objetivos = data.get('objetivos', {})

    carteira = advisor.calcular_carteira_ideal(patrimonio, objetivos)

    return jsonify(carteira)

@claude_ai_bp.route('/dica-diaria', methods=['GET'])
@jwt_required()
def get_dica_diaria():
    """Gera dica financeira personalizada"""
    user_id = int(get_jwt_identity())

    # Buscar dados do usuario
    investimentos = Investimento.query.filter_by(usuario_id=user_id).all()
    despesas = Despesa.query.filter_by(usuario_id=user_id, ativo=True).all()
    receitas = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()

    total_investido = sum(i.valor_investido for i in investimentos)
    total_despesas = sum(d.valor for d in despesas)
    total_receitas = sum(r.valor_bruto for r in receitas)

    dados_usuario = {
        "total_investido": total_investido,
        "total_despesas_mes": total_despesas,
        "total_receitas": total_receitas,
        "num_investimentos": len(investimentos),
        "num_despesas": len(despesas)
    }

    dica = advisor.gerar_dica_diaria(dados_usuario)

    return jsonify({"dica": dica})

@claude_ai_bp.route('/analise-financeira', methods=['GET'])
@jwt_required()
def get_analise_financeira():
    """Analise financeira completa do usuario"""
    user_id = int(get_jwt_identity())

    investimentos = Investimento.query.filter_by(usuario_id=user_id).all()
    despesas = Despesa.query.filter_by(usuario_id=user_id, ativo=True).all()
    receitas = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()

    total_investido = sum(i.valor_investido for i in investimentos)
    total_atual = sum(i.quantidade_cotas * i.preco_atual for i in investimentos)
    total_despesas = sum(d.valor for d in despesas)
    total_receitas = sum(r.valor_bruto for r in receitas)

    lucro_investimentos = total_atual - total_investido
    saldo_mensal = total_receitas - total_despesas

    # Categorizar despesas
    despesas_por_categoria = {}
    for d in despesas:
        if d.categoria not in despesas_por_categoria:
            despesas_por_categoria[d.categoria] = 0
        despesas_por_categoria[d.categoria] += d.valor

    # Distribuicao de investimentos
    inv_por_tipo = {}
    for i in investimentos:
        if i.tipo not in inv_por_tipo:
            inv_por_tipo[i.tipo] = {"investido": 0, "atual": 0}
        inv_por_tipo[i.tipo]["investido"] += i.valor_investido
        inv_por_tipo[i.tipo]["atual"] += i.quantidade_cotas * i.preco_atual

    return jsonify({
        "resumo": {
            "total_investido": total_investido,
            "patrimonio_atual": total_atual,
            "lucro_investimentos": lucro_investimentos,
            "roi_geral": (lucro_investimentos / total_investido * 100) if total_investido > 0 else 0,
            "receita_mensal": total_receitas,
            "despesa_mensal": total_despesas,
            "saldo_mensal": saldo_mensal
        },
        "despesas_por_categoria": despesas_por_categoria,
        "investimentos_por_tipo": inv_por_tipo,
        "meta_milhao": {
            "patrimonio_atual": total_atual,
            "falta": max(0, 1000000 - total_atual),
            "percentual": min(100, (total_atual / 1000000) * 100)
        }
    })

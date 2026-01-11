"""
Rotas para predicao e analise de fluxo de caixa.

Endpoints:
- GET /api/cashflow/predict - Previsoes para proximos meses
- GET /api/cashflow/patterns - Padroes identificados
- GET /api/cashflow/seasonality - Analise de sazonalidade
- GET /api/cashflow/alerts - Alertas de meses criticos
"""

from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from . import cashflow_bp
from services import CashflowPredictor
from models import CashflowPrediction
from database import db

# Instancia do predictor
predictor = CashflowPredictor()


@cashflow_bp.route('/predict', methods=['GET'])
@jwt_required()
def get_predictions():
    """
    Retorna previsoes de fluxo de caixa para os proximos meses.

    Query params:
    - periodo: 'proximo_mes', 'trimestre' ou 'semestre' (default: trimestre)
    - salvar: 'true' para salvar predicoes no banco (default: false)

    Returns:
        JSON com previsoes detalhadas, tendencias e insights da IA
    """
    user_id = int(get_jwt_identity())
    periodo = request.args.get('periodo', 'trimestre')
    salvar = request.args.get('salvar', 'false').lower() == 'true'

    try:
        if periodo == 'proximo_mes':
            resultado = predictor.prever_proximo_mes(user_id)
        elif periodo == 'semestre':
            resultado = predictor.prever_semestre(user_id)
        else:  # trimestre (default)
            resultado = predictor.prever_trimestre(user_id)

        if not resultado.get("sucesso"):
            return jsonify({
                "error": resultado.get("erro", "Erro ao gerar previsoes"),
                "dica": "Certifique-se de ter dados historicos de receitas e despesas"
            }), 400

        # Salvar previsoes se solicitado
        if salvar and resultado.get("sucesso"):
            previsoes = resultado.get("previsoes", [])
            if periodo == 'proximo_mes':
                previsoes = [resultado.get("previsao")]

            for previsao in previsoes:
                if previsao:
                    predictor.salvar_predicao(user_id, previsao)

        return jsonify(resultado)

    except Exception as e:
        print(f"Erro ao gerar previsoes: {e}")
        return jsonify({
            "error": "Erro interno ao processar previsoes",
            "detalhes": str(e)
        }), 500


@cashflow_bp.route('/predict/next-month', methods=['GET'])
@jwt_required()
def get_next_month_prediction():
    """
    Retorna previsao apenas para o proximo mes (endpoint simplificado).

    Returns:
        JSON com previsao do proximo mes
    """
    user_id = int(get_jwt_identity())

    try:
        resultado = predictor.prever_proximo_mes(user_id)

        if not resultado.get("sucesso"):
            return jsonify({
                "error": resultado.get("erro", "Erro ao gerar previsao"),
                "dica": "Adicione receitas e despesas para gerar previsoes"
            }), 400

        return jsonify(resultado)

    except Exception as e:
        print(f"Erro ao gerar previsao do proximo mes: {e}")
        return jsonify({"error": "Erro interno"}), 500


@cashflow_bp.route('/patterns', methods=['GET'])
@jwt_required()
def get_patterns():
    """
    Retorna padroes identificados nos gastos e receitas do usuario.

    Returns:
        JSON com padroes por categoria, tipos de despesa, tendencias e insights
    """
    user_id = int(get_jwt_identity())

    try:
        resultado = predictor.identificar_padroes(user_id)

        if not resultado.get("sucesso"):
            return jsonify({
                "error": resultado.get("erro", "Erro ao identificar padroes"),
                "dica": "E necessario ter historico de pelo menos 2 meses"
            }), 400

        return jsonify(resultado)

    except Exception as e:
        print(f"Erro ao identificar padroes: {e}")
        return jsonify({"error": "Erro interno"}), 500


@cashflow_bp.route('/seasonality', methods=['GET'])
@jwt_required()
def get_seasonality():
    """
    Retorna analise de sazonalidade dos dados financeiros.

    Identifica meses com gastos/receitas acima ou abaixo da media,
    permitindo planejamento antecipado.

    Returns:
        JSON com fatores sazonais por mes e meses criticos
    """
    user_id = int(get_jwt_identity())

    try:
        resultado = predictor.identificar_padroes(user_id)

        if not resultado.get("sucesso"):
            return jsonify({
                "error": resultado.get("erro", "Erro ao analisar sazonalidade"),
                "dica": "E necessario ter historico de varios meses"
            }), 400

        # Extrair apenas dados de sazonalidade
        sazonalidade = resultado.get("sazonalidade", {})

        # Adicionar resumo textual
        resumo = []
        if sazonalidade.get("meses_alta_despesa"):
            resumo.append(f"Meses com despesas elevadas: {', '.join(sazonalidade['meses_alta_despesa'])}")
        if sazonalidade.get("meses_baixa_despesa"):
            resumo.append(f"Meses com despesas reduzidas: {', '.join(sazonalidade['meses_baixa_despesa'])}")
        if sazonalidade.get("meses_alta_receita"):
            resumo.append(f"Meses com receitas elevadas: {', '.join(sazonalidade['meses_alta_receita'])}")
        if sazonalidade.get("meses_baixa_receita"):
            resumo.append(f"Meses com receitas reduzidas: {', '.join(sazonalidade['meses_baixa_receita'])}")

        return jsonify({
            "sucesso": True,
            "sazonalidade": sazonalidade,
            "resumo": resumo,
            "tem_sazonalidade": sazonalidade.get("tem_sazonalidade", False),
            "fatores_sazonais": sazonalidade.get("fatores_sazonais", {})
        })

    except Exception as e:
        print(f"Erro ao analisar sazonalidade: {e}")
        return jsonify({"error": "Erro interno"}), 500


@cashflow_bp.route('/alerts', methods=['GET'])
@jwt_required()
def get_alerts():
    """
    Retorna alertas sobre meses criticos no fluxo de caixa.

    Identifica meses com previsao de saldo negativo ou despesas
    extraordinariamente altas, com recomendacoes de preparacao.

    Returns:
        JSON com lista de alertas ordenados por severidade
    """
    user_id = int(get_jwt_identity())

    try:
        resultado = predictor.alertar_meses_criticos(user_id)

        if not resultado.get("sucesso"):
            return jsonify({
                "error": resultado.get("erro", "Erro ao gerar alertas"),
                "dica": "Adicione dados financeiros para receber alertas"
            }), 400

        return jsonify(resultado)

    except Exception as e:
        print(f"Erro ao gerar alertas: {e}")
        return jsonify({"error": "Erro interno"}), 500


@cashflow_bp.route('/history', methods=['GET'])
@jwt_required()
def get_prediction_history():
    """
    Retorna historico de previsoes salvas para o usuario.

    Query params:
    - limit: quantidade maxima de registros (default: 20)

    Returns:
        JSON com lista de previsoes salvas
    """
    user_id = int(get_jwt_identity())
    limit = request.args.get('limit', 20, type=int)

    try:
        previsoes = CashflowPrediction.query.filter_by(
            user_id=user_id
        ).order_by(
            CashflowPrediction.created_at.desc()
        ).limit(limit).all()

        return jsonify({
            "sucesso": True,
            "total": len(previsoes),
            "previsoes": [p.to_dict() for p in previsoes]
        })

    except Exception as e:
        print(f"Erro ao buscar historico: {e}")
        return jsonify({"error": "Erro interno"}), 500


@cashflow_bp.route('/compare', methods=['GET'])
@jwt_required()
def compare_predictions():
    """
    Compara previsoes anteriores com dados reais.

    Permite avaliar a acuracia das previsoes e ajustar confianca.

    Query params:
    - mes: mes de referencia (1-12)
    - ano: ano de referencia

    Returns:
        JSON com comparacao entre previsto e realizado
    """
    user_id = int(get_jwt_identity())
    mes = request.args.get('mes', type=int)
    ano = request.args.get('ano', type=int)

    if not mes or not ano:
        return jsonify({
            "error": "Parametros 'mes' e 'ano' sao obrigatorios"
        }), 400

    try:
        from models import Receita, Despesa

        # Buscar previsao salva
        previsao = CashflowPrediction.query.filter_by(
            user_id=user_id,
            mes_referencia=mes,
            ano_referencia=ano
        ).first()

        # Buscar dados reais
        receitas = Receita.query.filter_by(
            usuario_id=user_id,
            ativo=True
        ).all()

        despesas = Despesa.query.filter(
            Despesa.usuario_id == user_id,
            Despesa.ativo == True,
            db.extract('month', Despesa.data) == mes,
            db.extract('year', Despesa.data) == ano
        ).all()

        # Calcular receitas do mes (considerando tipo)
        receita_real = 0
        for r in receitas:
            meses_desde_inicio = (ano - r.data_inicio.year) * 12 + (mes - r.data_inicio.month)
            if r.tipo == 'unica':
                if r.data_inicio.month == mes and r.data_inicio.year == ano:
                    receita_real += r.valor_bruto * (1 - r.imposto)
            else:
                if meses_desde_inicio >= 0 and (not r.meses or meses_desde_inicio < r.meses):
                    receita_real += r.valor_bruto * (1 - r.imposto)

        despesa_real = sum(d.valor for d in despesas)
        saldo_real = receita_real - despesa_real

        resultado = {
            "sucesso": True,
            "mes": mes,
            "ano": ano,
            "valores_reais": {
                "receita": round(receita_real, 2),
                "despesa": round(despesa_real, 2),
                "saldo": round(saldo_real, 2)
            },
            "tinha_previsao": previsao is not None
        }

        if previsao:
            erro_receita = abs(previsao.receita_prevista - receita_real)
            erro_despesa = abs(previsao.despesa_prevista - despesa_real)
            erro_saldo = abs(previsao.saldo_previsto - saldo_real)

            acuracia_receita = max(0, 100 - (erro_receita / max(receita_real, 1) * 100))
            acuracia_despesa = max(0, 100 - (erro_despesa / max(despesa_real, 1) * 100))

            resultado["valores_previstos"] = {
                "receita": previsao.receita_prevista,
                "despesa": previsao.despesa_prevista,
                "saldo": previsao.saldo_previsto,
                "confianca": previsao.confianca
            }
            resultado["erros"] = {
                "receita": round(erro_receita, 2),
                "despesa": round(erro_despesa, 2),
                "saldo": round(erro_saldo, 2)
            }
            resultado["acuracia"] = {
                "receita": round(acuracia_receita, 1),
                "despesa": round(acuracia_despesa, 1),
                "media": round((acuracia_receita + acuracia_despesa) / 2, 1)
            }

        return jsonify(resultado)

    except Exception as e:
        print(f"Erro ao comparar previsoes: {e}")
        return jsonify({"error": "Erro interno"}), 500


@cashflow_bp.route('/summary', methods=['GET'])
@jwt_required()
def get_summary():
    """
    Retorna um resumo completo do fluxo de caixa.

    Combina previsoes, padroes, sazonalidade e alertas em um unico endpoint.

    Returns:
        JSON com resumo consolidado
    """
    user_id = int(get_jwt_identity())

    try:
        # Obter todos os dados
        previsao_trimestre = predictor.prever_trimestre(user_id)
        padroes = predictor.identificar_padroes(user_id)
        alertas = predictor.alertar_meses_criticos(user_id)

        if not previsao_trimestre.get("sucesso"):
            return jsonify({
                "error": "Dados insuficientes para resumo",
                "dica": "Adicione receitas e despesas para obter analises"
            }), 400

        # Construir resumo
        resumo = {
            "sucesso": True,
            "data_geracao": datetime.now().isoformat(),
            "previsao_proximos_3_meses": {
                "previsoes": previsao_trimestre.get("previsoes", []),
                "resumo": previsao_trimestre.get("resumo_trimestre", {}),
                "tendencias": previsao_trimestre.get("tendencias", {})
            },
            "padroes": {
                "categorias_principais": dict(
                    sorted(
                        padroes.get("padroes", {}).get("categorias", {}).items(),
                        key=lambda x: x[1].get("media_mensal", 0),
                        reverse=True
                    )[:5]
                ) if padroes.get("sucesso") else {},
                "proporcao_tipos": padroes.get("padroes", {}).get("proporcao_tipos", {})
            },
            "sazonalidade": padroes.get("sazonalidade", {}) if padroes.get("sucesso") else {},
            "alertas": {
                "total": alertas.get("total_alertas", 0) if alertas.get("sucesso") else 0,
                "lista": alertas.get("alertas", [])[:5] if alertas.get("sucesso") else [],
                "recomendacoes": alertas.get("recomendacoes_preparacao", []) if alertas.get("sucesso") else []
            },
            "insights": previsao_trimestre.get("insights", {})
        }

        return jsonify(resumo)

    except Exception as e:
        print(f"Erro ao gerar resumo: {e}")
        return jsonify({"error": "Erro interno"}), 500

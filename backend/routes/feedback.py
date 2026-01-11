"""
Routes para feedback de recomendacoes de IA

Endpoints para coletar feedback dos usuarios sobre recomendacoes,
visualizar metricas de acuracia e relatorios de performance.
"""

from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from . import feedback_bp
from database import db
from models import AIRecommendation, RecommendationFeedback, RecommendationAccuracy
from services.recommendation_tracker import recommendation_tracker


@feedback_bp.route('/recommendation/<int:recommendation_id>', methods=['POST'])
@jwt_required()
def submit_feedback(recommendation_id):
    """
    Submete feedback para uma recomendacao especifica

    Body JSON:
    {
        "seguiu_recomendacao": true/false,
        "resultado_real": 12.5,       // opcional - resultado obtido (ex: ROI)
        "resultado_previsto": 15.0,   // opcional - o que foi previsto
        "utilidade": 4,               // opcional - rating 1-5
        "comentario": "texto"         // opcional
    }
    """
    user_id = int(get_jwt_identity())
    data = request.get_json()

    if not data:
        return jsonify({"error": "Dados JSON necessarios"}), 400

    if 'seguiu_recomendacao' not in data:
        return jsonify({"error": "Campo 'seguiu_recomendacao' e obrigatorio"}), 400

    # Verificar se recomendacao existe e pertence ao usuario
    recommendation = AIRecommendation.query.filter_by(
        id=recommendation_id,
        user_id=user_id
    ).first()

    if not recommendation:
        return jsonify({"error": "Recomendacao nao encontrada"}), 404

    try:
        feedback = recommendation_tracker.registrar_feedback(
            recommendation_id=recommendation_id,
            user_id=user_id,
            seguiu=data['seguiu_recomendacao'],
            resultado_real=data.get('resultado_real'),
            resultado_previsto=data.get('resultado_previsto'),
            utilidade=data.get('utilidade'),
            comentario=data.get('comentario')
        )

        return jsonify({
            "message": "Feedback registrado com sucesso",
            "feedback": feedback.to_dict()
        }), 201

    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Erro ao registrar feedback: {str(e)}"}), 500


@feedback_bp.route('/pending', methods=['GET'])
@jwt_required()
def get_pending_recommendations():
    """
    Retorna recomendacoes pendentes de feedback do usuario

    Query params:
    - dias: numero de dias atras para buscar (default: 30)
    """
    user_id = int(get_jwt_identity())
    dias = request.args.get('dias', 30, type=int)

    try:
        recomendacoes = recommendation_tracker.obter_recomendacoes_pendentes_feedback(
            user_id=user_id,
            dias_atras=dias
        )

        return jsonify({
            "total": len(recomendacoes),
            "periodo_dias": dias,
            "recomendacoes": [r.to_dict() for r in recomendacoes]
        })

    except Exception as e:
        return jsonify({"error": f"Erro ao buscar recomendacoes pendentes: {str(e)}"}), 500


@feedback_bp.route('/accuracy', methods=['GET'])
@jwt_required()
def get_accuracy_metrics():
    """
    Retorna metricas de acuracia das recomendacoes

    Query params:
    - tipo: filtrar por tipo (investimento, despesa, meta, geral)
    - periodo: formato "YYYY-MM" ou "YYYY"
    - modelo: nome do modelo especifico
    """
    tipo = request.args.get('tipo')
    periodo = request.args.get('periodo')
    modelo = request.args.get('modelo')

    try:
        metricas = recommendation_tracker.calcular_acuracia(
            tipo=tipo,
            periodo=periodo,
            modelo=modelo
        )

        return jsonify({
            "filtros": {
                "tipo": tipo,
                "periodo": periodo,
                "modelo": modelo
            },
            "metricas": metricas
        })

    except Exception as e:
        return jsonify({"error": f"Erro ao calcular acuracia: {str(e)}"}), 500


@feedback_bp.route('/report', methods=['GET'])
@jwt_required()
def get_performance_report():
    """
    Retorna relatorio completo de performance das recomendacoes

    Inclui:
    - Resumo geral
    - Metricas por tipo de recomendacao
    - Metricas por modelo
    - Tendencias mensais
    - Insights e sugestoes
    """
    try:
        relatorio = recommendation_tracker.gerar_relatorio_performance()
        return jsonify(relatorio)

    except Exception as e:
        return jsonify({"error": f"Erro ao gerar relatorio: {str(e)}"}), 500


@feedback_bp.route('/adjustments', methods=['GET'])
@jwt_required()
def get_prompt_adjustments():
    """
    Retorna sugestoes de ajustes nos prompts baseado em feedback

    Util para admin/desenvolvimento para melhorar as recomendacoes
    """
    try:
        ajustes = recommendation_tracker.ajustar_prompts_baseado_em_feedback()
        return jsonify(ajustes)

    except Exception as e:
        return jsonify({"error": f"Erro ao calcular ajustes: {str(e)}"}), 500


@feedback_bp.route('/user-stats', methods=['GET'])
@jwt_required()
def get_user_statistics():
    """
    Retorna estatisticas de recomendacoes do usuario logado

    Inclui:
    - Total de recomendacoes recebidas
    - Total de feedbacks dados
    - Taxa de feedback
    - Taxa de seguimento
    - Utilidade media
    - Pendentes de feedback
    """
    user_id = int(get_jwt_identity())

    try:
        estatisticas = recommendation_tracker.obter_estatisticas_usuario(user_id)
        return jsonify(estatisticas)

    except Exception as e:
        return jsonify({"error": f"Erro ao buscar estatisticas: {str(e)}"}), 500


@feedback_bp.route('/history', methods=['GET'])
@jwt_required()
def get_feedback_history():
    """
    Retorna historico de feedbacks do usuario

    Query params:
    - tipo: filtrar por tipo de recomendacao
    - limit: limite de resultados (default: 50)
    - offset: offset para paginacao (default: 0)
    """
    user_id = int(get_jwt_identity())
    tipo = request.args.get('tipo')
    limit = request.args.get('limit', 50, type=int)
    offset = request.args.get('offset', 0, type=int)

    try:
        query = db.session.query(
            RecommendationFeedback,
            AIRecommendation
        ).join(
            AIRecommendation,
            AIRecommendation.id == RecommendationFeedback.recommendation_id
        ).filter(
            RecommendationFeedback.user_id == user_id
        )

        if tipo:
            query = query.filter(AIRecommendation.tipo == tipo)

        query = query.order_by(
            RecommendationFeedback.created_at.desc()
        )

        total = query.count()
        results = query.offset(offset).limit(limit).all()

        historico = []
        for feedback, recommendation in results:
            item = feedback.to_dict()
            item['recommendation'] = {
                "id": recommendation.id,
                "tipo": recommendation.tipo,
                "conteudo": recommendation.conteudo,
                "modelo_usado": recommendation.modelo_usado,
                "created_at": recommendation.created_at.isoformat() if recommendation.created_at else None
            }
            historico.append(item)

        return jsonify({
            "total": total,
            "limit": limit,
            "offset": offset,
            "historico": historico
        })

    except Exception as e:
        return jsonify({"error": f"Erro ao buscar historico: {str(e)}"}), 500


@feedback_bp.route('/recommendation/<int:recommendation_id>', methods=['GET'])
@jwt_required()
def get_recommendation_details(recommendation_id):
    """
    Retorna detalhes de uma recomendacao especifica com seus feedbacks
    """
    user_id = int(get_jwt_identity())

    recommendation = AIRecommendation.query.filter_by(
        id=recommendation_id,
        user_id=user_id
    ).first()

    if not recommendation:
        return jsonify({"error": "Recomendacao nao encontrada"}), 404

    return jsonify(recommendation.to_dict())


@feedback_bp.route('/accuracy/historical', methods=['GET'])
@jwt_required()
def get_historical_accuracy():
    """
    Retorna historico de acuracia armazenado

    Query params:
    - tipo: filtrar por tipo
    - meses: numero de meses para buscar (default: 12)
    """
    tipo = request.args.get('tipo')
    meses = request.args.get('meses', 12, type=int)

    try:
        query = RecommendationAccuracy.query

        if tipo:
            query = query.filter_by(tipo=tipo)

        query = query.order_by(
            RecommendationAccuracy.periodo.desc()
        ).limit(meses * 4)  # 4 tipos possiveis

        resultados = query.all()

        return jsonify({
            "total": len(resultados),
            "accuracy_history": [r.to_dict() for r in resultados]
        })

    except Exception as e:
        return jsonify({"error": f"Erro ao buscar historico de acuracia: {str(e)}"}), 500


@feedback_bp.route('/bulk', methods=['POST'])
@jwt_required()
def submit_bulk_feedback():
    """
    Submete feedback para multiplas recomendacoes de uma vez

    Body JSON:
    {
        "feedbacks": [
            {
                "recommendation_id": 1,
                "seguiu_recomendacao": true,
                "utilidade": 5
            },
            {
                "recommendation_id": 2,
                "seguiu_recomendacao": false,
                "comentario": "Nao foi relevante"
            }
        ]
    }
    """
    user_id = int(get_jwt_identity())
    data = request.get_json()

    if not data or 'feedbacks' not in data:
        return jsonify({"error": "Lista de feedbacks necessaria"}), 400

    feedbacks_list = data['feedbacks']
    if not isinstance(feedbacks_list, list):
        return jsonify({"error": "'feedbacks' deve ser uma lista"}), 400

    resultados = {
        "sucesso": [],
        "erros": []
    }

    for fb in feedbacks_list:
        rec_id = fb.get('recommendation_id')
        if not rec_id:
            resultados["erros"].append({
                "recommendation_id": None,
                "erro": "recommendation_id e obrigatorio"
            })
            continue

        if 'seguiu_recomendacao' not in fb:
            resultados["erros"].append({
                "recommendation_id": rec_id,
                "erro": "seguiu_recomendacao e obrigatorio"
            })
            continue

        # Verificar se recomendacao pertence ao usuario
        recommendation = AIRecommendation.query.filter_by(
            id=rec_id,
            user_id=user_id
        ).first()

        if not recommendation:
            resultados["erros"].append({
                "recommendation_id": rec_id,
                "erro": "Recomendacao nao encontrada"
            })
            continue

        try:
            feedback = recommendation_tracker.registrar_feedback(
                recommendation_id=rec_id,
                user_id=user_id,
                seguiu=fb['seguiu_recomendacao'],
                resultado_real=fb.get('resultado_real'),
                resultado_previsto=fb.get('resultado_previsto'),
                utilidade=fb.get('utilidade'),
                comentario=fb.get('comentario')
            )

            resultados["sucesso"].append({
                "recommendation_id": rec_id,
                "feedback_id": feedback.id
            })

        except Exception as e:
            resultados["erros"].append({
                "recommendation_id": rec_id,
                "erro": str(e)
            })

    return jsonify({
        "message": f"{len(resultados['sucesso'])} feedbacks registrados, {len(resultados['erros'])} erros",
        "resultados": resultados
    }), 201 if resultados["sucesso"] else 400

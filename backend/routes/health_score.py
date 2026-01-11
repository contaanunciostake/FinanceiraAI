"""
Financial Health Score Routes
Endpoints for calculating and retrieving financial health scores
"""

from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from . import health_score_bp
from services import FinancialHealthCalculator
from models import (
    Investimento, Despesa, Receita, ConfiguracaoUsuario,
    FinancialHealthSnapshot
)
from database import db
from datetime import datetime, timedelta
from sqlalchemy import desc


# Initialize the calculator
health_calculator = FinancialHealthCalculator()


@health_score_bp.route('/api/health-score', methods=['GET'])
@jwt_required()
def get_health_score():
    """
    Get current health score with full breakdown.
    Returns the most recent snapshot or calculates a new one if none exists
    or if the most recent is older than 24 hours.
    """
    user_id = int(get_jwt_identity())

    try:
        # Check for recent snapshot (within last 24 hours)
        recent_snapshot = FinancialHealthSnapshot.query.filter_by(
            usuario_id=user_id
        ).order_by(desc(FinancialHealthSnapshot.created_at)).first()

        # If no snapshot exists or it's older than 24 hours, calculate new one
        if not recent_snapshot or (
            datetime.utcnow() - recent_snapshot.created_at > timedelta(hours=24)
        ):
            # Calculate new score
            result = _calculate_score_for_user(user_id)
            if "error" in result:
                return jsonify(result), 400

            # Get AI recommendations
            ai_recs = health_calculator.gerar_recomendacoes_ia(
                result, {"user_id": user_id}
            )

            # Calculate trend
            historico = FinancialHealthSnapshot.query.filter_by(
                usuario_id=user_id
            ).order_by(desc(FinancialHealthSnapshot.created_at)).limit(5).all()

            tendencia_info = health_calculator.calcular_tendencia(
                result["score"],
                [s.to_summary() for s in historico]
            )

            # Save new snapshot
            snapshot = FinancialHealthSnapshot(
                usuario_id=user_id,
                score=result["score"],
                componentes=result["componentes"],
                recomendacoes=ai_recs.get("recomendacoes", []),
                pontos_fortes=result["pontos_fortes"],
                pontos_fracos=result["pontos_fracos"],
                proximos_passos=ai_recs.get("proximos_passos", []),
                tendencia=tendencia_info["tendencia"],
                variacao_score=tendencia_info["variacao"],
                dados_calculo=result["dados_calculo"],
                meta_comparacao=result.get("meta_comparacao")
            )
            db.session.add(snapshot)
            db.session.commit()

            response_data = snapshot.to_dict()
            response_data["insight_principal"] = ai_recs.get("insight_principal", "")
            response_data["projecao"] = ai_recs.get("projecao", "")
            response_data["is_fresh"] = True

            return jsonify(response_data)

        # Return existing snapshot
        response_data = recent_snapshot.to_dict()
        response_data["is_fresh"] = False
        response_data["age_hours"] = round(
            (datetime.utcnow() - recent_snapshot.created_at).total_seconds() / 3600, 1
        )

        return jsonify(response_data)

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Erro ao calcular score: {str(e)}"}), 500


@health_score_bp.route('/api/health-score/history', methods=['GET'])
@jwt_required()
def get_health_score_history():
    """
    Get score history over time for trend analysis and visualization.
    Supports pagination and date filtering.
    """
    user_id = int(get_jwt_identity())

    try:
        # Pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 30, type=int)
        per_page = min(per_page, 100)  # Limit max per page

        # Date filtering
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        query = FinancialHealthSnapshot.query.filter_by(usuario_id=user_id)

        if start_date:
            try:
                start = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                query = query.filter(FinancialHealthSnapshot.created_at >= start)
            except ValueError:
                pass

        if end_date:
            try:
                end = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                query = query.filter(FinancialHealthSnapshot.created_at <= end)
            except ValueError:
                pass

        # Order by date descending
        query = query.order_by(desc(FinancialHealthSnapshot.created_at))

        # Paginate
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)

        # Get summaries for list view
        snapshots = [s.to_summary() for s in pagination.items]

        # Calculate overall trend
        all_scores = [s["score"] for s in snapshots]
        trend_data = None
        if len(all_scores) >= 2:
            first_score = all_scores[-1]  # Oldest
            last_score = all_scores[0]   # Most recent
            overall_change = last_score - first_score

            trend_data = {
                "overall_change": round(overall_change, 1),
                "direction": "melhorando" if overall_change > 5 else (
                    "piorando" if overall_change < -5 else "estavel"
                ),
                "min_score": round(min(all_scores), 1),
                "max_score": round(max(all_scores), 1),
                "avg_score": round(sum(all_scores) / len(all_scores), 1)
            }

        return jsonify({
            "snapshots": snapshots,
            "trend": trend_data,
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": pagination.total,
                "pages": pagination.pages,
                "has_next": pagination.has_next,
                "has_prev": pagination.has_prev
            }
        })

    except Exception as e:
        return jsonify({"error": f"Erro ao buscar historico: {str(e)}"}), 500


@health_score_bp.route('/api/health-score/calculate', methods=['POST'])
@jwt_required()
def force_calculate_health_score():
    """
    Force recalculation of health score regardless of cache.
    Useful when user has made significant changes to their finances.
    """
    user_id = int(get_jwt_identity())

    try:
        # Calculate new score
        result = _calculate_score_for_user(user_id)
        if "error" in result:
            return jsonify(result), 400

        # Get AI recommendations
        ai_recs = health_calculator.gerar_recomendacoes_ia(
            result, {"user_id": user_id}
        )

        # Calculate trend
        historico = FinancialHealthSnapshot.query.filter_by(
            usuario_id=user_id
        ).order_by(desc(FinancialHealthSnapshot.created_at)).limit(5).all()

        tendencia_info = health_calculator.calcular_tendencia(
            result["score"],
            [s.to_summary() for s in historico]
        )

        # Save new snapshot
        snapshot = FinancialHealthSnapshot(
            usuario_id=user_id,
            score=result["score"],
            componentes=result["componentes"],
            recomendacoes=ai_recs.get("recomendacoes", []),
            pontos_fortes=result["pontos_fortes"],
            pontos_fracos=result["pontos_fracos"],
            proximos_passos=ai_recs.get("proximos_passos", []),
            tendencia=tendencia_info["tendencia"],
            variacao_score=tendencia_info["variacao"],
            dados_calculo=result["dados_calculo"],
            meta_comparacao=result.get("meta_comparacao")
        )
        db.session.add(snapshot)
        db.session.commit()

        response_data = snapshot.to_dict()
        response_data["insight_principal"] = ai_recs.get("insight_principal", "")
        response_data["projecao"] = ai_recs.get("projecao", "")
        response_data["recalculated"] = True

        return jsonify(response_data)

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Erro ao recalcular score: {str(e)}"}), 500


@health_score_bp.route('/api/health-score/recommendations', methods=['GET'])
@jwt_required()
def get_health_recommendations():
    """
    Get AI-generated recommendations based on current financial health.
    Returns actionable next steps with priorities.
    """
    user_id = int(get_jwt_identity())

    try:
        # Get most recent snapshot
        snapshot = FinancialHealthSnapshot.query.filter_by(
            usuario_id=user_id
        ).order_by(desc(FinancialHealthSnapshot.created_at)).first()

        if not snapshot:
            # Calculate if no snapshot exists
            result = _calculate_score_for_user(user_id)
            if "error" in result:
                return jsonify(result), 400

            ai_recs = health_calculator.gerar_recomendacoes_ia(
                result, {"user_id": user_id}
            )

            return jsonify({
                "score": result["score"],
                "recomendacoes": ai_recs.get("recomendacoes", []),
                "proximos_passos": ai_recs.get("proximos_passos", []),
                "insight_principal": ai_recs.get("insight_principal", ""),
                "projecao": ai_recs.get("projecao", ""),
                "pontos_fortes": result["pontos_fortes"],
                "pontos_fracos": result["pontos_fracos"]
            })

        # Check if recommendations are stale (older than 7 days)
        force_refresh = request.args.get('refresh', 'false').lower() == 'true'
        is_stale = (datetime.utcnow() - snapshot.created_at) > timedelta(days=7)

        if force_refresh or (is_stale and not snapshot.recomendacoes):
            # Regenerate recommendations
            result = {
                "score": snapshot.score,
                "componentes": snapshot.componentes,
                "pontos_fortes": snapshot.pontos_fortes,
                "pontos_fracos": snapshot.pontos_fracos,
                "dados_calculo": snapshot.dados_calculo,
                "meta_comparacao": snapshot.meta_comparacao
            }

            ai_recs = health_calculator.gerar_recomendacoes_ia(
                result, {"user_id": user_id}
            )

            # Update snapshot with new recommendations
            snapshot.recomendacoes = ai_recs.get("recomendacoes", [])
            snapshot.proximos_passos = ai_recs.get("proximos_passos", [])
            db.session.commit()

            return jsonify({
                "score": snapshot.score,
                "recomendacoes": ai_recs.get("recomendacoes", []),
                "proximos_passos": ai_recs.get("proximos_passos", []),
                "insight_principal": ai_recs.get("insight_principal", ""),
                "projecao": ai_recs.get("projecao", ""),
                "pontos_fortes": snapshot.pontos_fortes,
                "pontos_fracos": snapshot.pontos_fracos,
                "refreshed": True
            })

        return jsonify({
            "score": snapshot.score,
            "recomendacoes": snapshot.recomendacoes or [],
            "proximos_passos": snapshot.proximos_passos or [],
            "insight_principal": "",
            "projecao": "",
            "pontos_fortes": snapshot.pontos_fortes or [],
            "pontos_fracos": snapshot.pontos_fracos or [],
            "last_updated": snapshot.created_at.isoformat()
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Erro ao buscar recomendacoes: {str(e)}"}), 500


@health_score_bp.route('/api/health-score/components', methods=['GET'])
@jwt_required()
def get_score_components():
    """
    Get detailed breakdown of score components.
    Useful for displaying individual component cards/charts.
    """
    user_id = int(get_jwt_identity())

    try:
        # Get most recent snapshot
        snapshot = FinancialHealthSnapshot.query.filter_by(
            usuario_id=user_id
        ).order_by(desc(FinancialHealthSnapshot.created_at)).first()

        if not snapshot:
            result = _calculate_score_for_user(user_id)
            if "error" in result:
                return jsonify(result), 400

            return jsonify({
                "score": result["score"],
                "componentes": result["componentes"],
                "dados_calculo": result["dados_calculo"]
            })

        return jsonify({
            "score": snapshot.score,
            "componentes": snapshot.componentes,
            "dados_calculo": snapshot.dados_calculo,
            "last_updated": snapshot.created_at.isoformat()
        })

    except Exception as e:
        return jsonify({"error": f"Erro ao buscar componentes: {str(e)}"}), 500


@health_score_bp.route('/api/health-score/compare', methods=['GET'])
@jwt_required()
def compare_scores():
    """
    Compare scores between two periods.
    Useful for showing progress over time.
    """
    user_id = int(get_jwt_identity())

    try:
        # Get comparison period (default: last month)
        period = request.args.get('period', 'month')

        if period == 'week':
            delta = timedelta(days=7)
        elif period == 'month':
            delta = timedelta(days=30)
        elif period == 'quarter':
            delta = timedelta(days=90)
        elif period == 'year':
            delta = timedelta(days=365)
        else:
            delta = timedelta(days=30)

        # Get current score
        current = FinancialHealthSnapshot.query.filter_by(
            usuario_id=user_id
        ).order_by(desc(FinancialHealthSnapshot.created_at)).first()

        if not current:
            return jsonify({"error": "Sem dados para comparacao"}), 404

        # Get score from the comparison period
        compare_date = datetime.utcnow() - delta
        past = FinancialHealthSnapshot.query.filter(
            FinancialHealthSnapshot.usuario_id == user_id,
            FinancialHealthSnapshot.created_at <= compare_date
        ).order_by(desc(FinancialHealthSnapshot.created_at)).first()

        if not past:
            return jsonify({
                "current": current.to_summary(),
                "past": None,
                "comparison": {
                    "available": False,
                    "message": f"Sem dados de {period} atras para comparacao"
                }
            })

        # Calculate comparison
        score_change = current.score - past.score
        components_comparison = {}

        if current.componentes and past.componentes:
            for key in current.componentes:
                if key in past.componentes:
                    curr_score = current.componentes[key].get('score', 0)
                    past_score = past.componentes[key].get('score', 0)
                    components_comparison[key] = {
                        "current": curr_score,
                        "past": past_score,
                        "change": round(curr_score - past_score, 1),
                        "direction": "melhorou" if curr_score > past_score else (
                            "piorou" if curr_score < past_score else "estavel"
                        )
                    }

        return jsonify({
            "current": current.to_summary(),
            "past": past.to_summary(),
            "comparison": {
                "available": True,
                "period": period,
                "score_change": round(score_change, 1),
                "direction": "melhorou" if score_change > 0 else (
                    "piorou" if score_change < 0 else "estavel"
                ),
                "components": components_comparison
            }
        })

    except Exception as e:
        return jsonify({"error": f"Erro ao comparar scores: {str(e)}"}), 500


def _calculate_score_for_user(user_id: int) -> dict:
    """
    Helper function to calculate score for a user.
    Fetches all necessary data and calls the calculator.
    """
    # Fetch user data
    receitas = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()
    despesas = Despesa.query.filter_by(usuario_id=user_id, ativo=True).all()
    investimentos = Investimento.query.filter_by(usuario_id=user_id).all()

    # Get user configuration for goals
    config = ConfiguracaoUsuario.query.filter_by(usuario_id=user_id).first()
    meta_config = None
    if config:
        meta_config = {
            "meta_valor": config.meta_valor,
            "meta_prazo": config.meta_prazo.isoformat() if config.meta_prazo else None,
            "meta_descricao": config.meta_descricao
        }

    # Convert to dict format
    receitas_dict = [r.to_dict() for r in receitas]
    despesas_dict = [d.to_dict() for d in despesas]
    investimentos_dict = [i.to_dict() for i in investimentos]

    # Calculate score
    result = health_calculator.calcular_score_completo(
        receitas=receitas_dict,
        despesas=despesas_dict,
        investimentos=investimentos_dict,
        meta_config=meta_config
    )

    return result

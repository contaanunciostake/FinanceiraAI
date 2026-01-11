"""
Financial Scenario Simulation Routes
Endpoints for simulating and analyzing financial scenarios
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from database import db
from models import Usuario, Receita, Despesa, Investimento, ScenarioSimulation
from services.scenario_simulator import ScenarioSimulator, TipoCenario
import json
from datetime import datetime

scenarios_bp = Blueprint('scenarios', __name__)

# Initialize the scenario simulator
simulator = ScenarioSimulator()


def get_user_financial_data(user_id: int) -> dict:
    """
    Retrieves all financial data for a user.
    Used as input for scenario simulations.
    """
    receitas = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()
    despesas = Despesa.query.filter_by(usuario_id=user_id, ativo=True).all()
    investimentos = Investimento.query.filter_by(usuario_id=user_id).all()

    return {
        "receitas": [r.to_dict() for r in receitas],
        "despesas": [d.to_dict() for d in despesas],
        "investimentos": [i.to_dict() for i in investimentos]
    }


@scenarios_bp.route('/api/scenarios/templates', methods=['GET'])
@jwt_required()
def get_templates():
    """
    GET /api/scenarios/templates
    Returns available scenario templates for the frontend.
    """
    try:
        templates = simulator.get_templates()
        return jsonify({
            "success": True,
            "templates": templates,
            "total": len(templates)
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@scenarios_bp.route('/api/scenarios/simulate', methods=['POST'])
@jwt_required()
def simulate_scenario():
    """
    POST /api/scenarios/simulate
    Runs a financial scenario simulation.

    Request body:
    {
        "pergunta": "E se eu aumentar investimentos em 20%?",
        "tipo_cenario": "aumentar_investimentos",
        "parametros": {
            "percentual_aumento": 20
        },
        "projecao_meses": 60  // optional, default 60
    }

    Returns complete simulation with:
    - Financial projections (short, medium, long term)
    - Health score impact
    - Identified risks
    - AI recommendations
    """
    try:
        user_id = get_jwt_identity()
        data = request.get_json()

        if not data:
            return jsonify({
                "success": False,
                "error": "Request body is required"
            }), 400

        pergunta = data.get("pergunta")
        tipo_cenario = data.get("tipo_cenario", TipoCenario.CUSTOM)
        parametros = data.get("parametros", {})
        projecao_meses = data.get("projecao_meses", 60)

        if not pergunta:
            return jsonify({
                "success": False,
                "error": "Field 'pergunta' is required"
            }), 400

        # Validate projection period
        if projecao_meses < 1 or projecao_meses > 360:
            return jsonify({
                "success": False,
                "error": "projecao_meses must be between 1 and 360"
            }), 400

        # Get user's current financial data
        dados_financeiros = get_user_financial_data(user_id)

        # Run simulation
        resultado = simulator.simulate(
            user_id=user_id,
            pergunta=pergunta,
            tipo_cenario=tipo_cenario,
            parametros=parametros,
            dados_financeiros=dados_financeiros,
            projecao_meses=projecao_meses
        )

        # Save simulation to database
        simulation = ScenarioSimulation(
            user_id=user_id,
            pergunta=pergunta,
            tipo_cenario=tipo_cenario,
            parametros=json.dumps(parametros),
            resultado=json.dumps(resultado),
            projecao_meses=projecao_meses,
            score_antes=resultado.get("impacto_score", {}).get("score_atual"),
            score_depois=resultado.get("impacto_score", {}).get("score_projetado")
        )
        db.session.add(simulation)
        db.session.commit()

        return jsonify({
            "success": True,
            "simulation_id": simulation.id,
            "resultado": resultado
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@scenarios_bp.route('/api/scenarios/history', methods=['GET'])
@jwt_required()
def get_simulation_history():
    """
    GET /api/scenarios/history
    Returns past simulations for the user.

    Query params:
    - limit: Max number of results (default 20)
    - offset: Skip first N results (default 0)
    - tipo_cenario: Filter by scenario type (optional)
    """
    try:
        user_id = get_jwt_identity()

        limit = request.args.get('limit', 20, type=int)
        offset = request.args.get('offset', 0, type=int)
        tipo_cenario = request.args.get('tipo_cenario', None)

        # Build query
        query = ScenarioSimulation.query.filter_by(user_id=user_id)

        if tipo_cenario:
            query = query.filter_by(tipo_cenario=tipo_cenario)

        # Order by most recent
        query = query.order_by(ScenarioSimulation.created_at.desc())

        # Get total count before pagination
        total = query.count()

        # Apply pagination
        simulations = query.offset(offset).limit(limit).all()

        return jsonify({
            "success": True,
            "simulations": [s.to_summary() for s in simulations],
            "total": total,
            "limit": limit,
            "offset": offset
        }), 200

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@scenarios_bp.route('/api/scenarios/<int:simulation_id>', methods=['GET'])
@jwt_required()
def get_simulation_detail(simulation_id):
    """
    GET /api/scenarios/<simulation_id>
    Returns detailed result of a specific simulation.
    """
    try:
        user_id = get_jwt_identity()

        simulation = ScenarioSimulation.query.filter_by(
            id=simulation_id,
            user_id=user_id
        ).first()

        if not simulation:
            return jsonify({
                "success": False,
                "error": "Simulation not found"
            }), 404

        return jsonify({
            "success": True,
            "simulation": simulation.to_dict()
        }), 200

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@scenarios_bp.route('/api/scenarios/<int:simulation_id>', methods=['DELETE'])
@jwt_required()
def delete_simulation(simulation_id):
    """
    DELETE /api/scenarios/<simulation_id>
    Deletes a specific simulation.
    """
    try:
        user_id = get_jwt_identity()

        simulation = ScenarioSimulation.query.filter_by(
            id=simulation_id,
            user_id=user_id
        ).first()

        if not simulation:
            return jsonify({
                "success": False,
                "error": "Simulation not found"
            }), 404

        db.session.delete(simulation)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Simulation deleted successfully"
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@scenarios_bp.route('/api/scenarios/compare', methods=['POST'])
@jwt_required()
def compare_scenarios():
    """
    POST /api/scenarios/compare
    Compares multiple scenarios side by side.

    Request body:
    {
        "cenarios": [
            {
                "pergunta": "E se eu aumentar investimentos em 10%?",
                "tipo": "aumentar_investimentos",
                "parametros": {"percentual_aumento": 10}
            },
            {
                "pergunta": "E se eu aumentar investimentos em 30%?",
                "tipo": "aumentar_investimentos",
                "parametros": {"percentual_aumento": 30}
            }
        ],
        "projecao_meses": 60  // optional, applies to all scenarios
    }

    Returns comparative analysis with best scenario recommendation.
    """
    try:
        user_id = get_jwt_identity()
        data = request.get_json()

        if not data:
            return jsonify({
                "success": False,
                "error": "Request body is required"
            }), 400

        cenarios = data.get("cenarios", [])
        projecao_meses = data.get("projecao_meses", 60)

        if not cenarios or len(cenarios) < 2:
            return jsonify({
                "success": False,
                "error": "At least 2 scenarios are required for comparison"
            }), 400

        if len(cenarios) > 5:
            return jsonify({
                "success": False,
                "error": "Maximum 5 scenarios allowed for comparison"
            }), 400

        # Add projection period to each scenario
        for cenario in cenarios:
            cenario["projecao_meses"] = projecao_meses

        # Get user's financial data
        dados_financeiros = get_user_financial_data(user_id)

        # Run comparison
        comparacao = simulator.compare_scenarios(
            user_id=user_id,
            cenarios=cenarios,
            dados_financeiros=dados_financeiros
        )

        # Save each simulation to database
        simulation_ids = []
        for resultado in comparacao.get("cenarios", []):
            cenario = resultado.get("cenario", {})
            resultado_sim = resultado.get("resultado", {})

            simulation = ScenarioSimulation(
                user_id=user_id,
                pergunta=cenario.get("pergunta", "Cenario de comparacao"),
                tipo_cenario=cenario.get("tipo", TipoCenario.CUSTOM),
                parametros=json.dumps(cenario.get("parametros", {})),
                resultado=json.dumps(resultado_sim),
                projecao_meses=projecao_meses,
                score_antes=resultado_sim.get("impacto_score", {}).get("score_atual"),
                score_depois=resultado_sim.get("impacto_score", {}).get("score_projetado")
            )
            db.session.add(simulation)
            db.session.flush()  # Get the ID without committing
            simulation_ids.append(simulation.id)

        db.session.commit()

        return jsonify({
            "success": True,
            "simulation_ids": simulation_ids,
            "comparacao": comparacao
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@scenarios_bp.route('/api/scenarios/quick-simulate', methods=['POST'])
@jwt_required()
def quick_simulate():
    """
    POST /api/scenarios/quick-simulate
    Quick simulation using natural language processing.
    Automatically detects scenario type from the question.

    Request body:
    {
        "pergunta": "E se eu tiver um filho?"
    }

    Returns simulation result with detected scenario type.
    """
    try:
        user_id = get_jwt_identity()
        data = request.get_json()

        if not data:
            return jsonify({
                "success": False,
                "error": "Request body is required"
            }), 400

        pergunta = data.get("pergunta", "").lower().strip()

        if not pergunta:
            return jsonify({
                "success": False,
                "error": "Field 'pergunta' is required"
            }), 400

        # Auto-detect scenario type and parameters from question
        tipo_cenario, parametros = detect_scenario_from_question(pergunta)

        # Get user's financial data
        dados_financeiros = get_user_financial_data(user_id)

        # Run simulation
        resultado = simulator.simulate(
            user_id=user_id,
            pergunta=pergunta,
            tipo_cenario=tipo_cenario,
            parametros=parametros,
            dados_financeiros=dados_financeiros,
            projecao_meses=60
        )

        # Save to database
        simulation = ScenarioSimulation(
            user_id=user_id,
            pergunta=pergunta,
            tipo_cenario=tipo_cenario,
            parametros=json.dumps(parametros),
            resultado=json.dumps(resultado),
            projecao_meses=60,
            score_antes=resultado.get("impacto_score", {}).get("score_atual"),
            score_depois=resultado.get("impacto_score", {}).get("score_projetado")
        )
        db.session.add(simulation)
        db.session.commit()

        return jsonify({
            "success": True,
            "simulation_id": simulation.id,
            "detected_scenario": tipo_cenario,
            "detected_parameters": parametros,
            "resultado": resultado
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


def detect_scenario_from_question(pergunta: str) -> tuple:
    """
    Detects scenario type and extracts parameters from natural language question.
    Returns tuple of (tipo_cenario, parametros)
    """
    import re

    pergunta_lower = pergunta.lower()

    # Detect "aumentar investimentos" scenario
    if any(word in pergunta_lower for word in ["aumentar investimento", "investir mais", "aumentar aporte"]):
        # Try to extract percentage
        match = re.search(r'(\d+)\s*%', pergunta)
        percentual = int(match.group(1)) if match else 20
        return (TipoCenario.AUMENTAR_INVESTIMENTOS, {"percentual_aumento": percentual})

    # Detect "perder emprego" scenario
    if any(word in pergunta_lower for word in ["perder emprego", "perder o emprego", "ficar desempregado", "demissao", "demitido"]):
        return (TipoCenario.PERDER_EMPREGO, {"meses_reserva": 6})

    # Detect "selic" scenario
    if "selic" in pergunta_lower or "taxa de juros" in pergunta_lower:
        # Try to extract new rate
        match = re.search(r'(\d+(?:[.,]\d+)?)\s*%', pergunta)
        nova_selic = float(match.group(1).replace(',', '.')) if match else 10.0
        return (TipoCenario.SELIC_MUDANCA, {"nova_selic": nova_selic})

    # Detect "comprar imovel" scenario
    if any(word in pergunta_lower for word in ["comprar imovel", "comprar casa", "comprar apartamento", "comprar um imovel"]):
        # Try to extract value
        match = re.search(r'r?\$?\s*([\d.,]+)\s*(mil|milhao|milhoes)?', pergunta_lower)
        if match:
            valor = float(match.group(1).replace('.', '').replace(',', '.'))
            multiplicador = match.group(2)
            if multiplicador:
                if "mil" in multiplicador:
                    valor *= 1000
                elif "milh" in multiplicador:
                    valor *= 1000000
            valor_imovel = valor
        else:
            valor_imovel = 500000
        return (TipoCenario.COMPRAR_IMOVEL, {
            "valor_imovel": valor_imovel,
            "entrada_percentual": 20,
            "prazo_anos": 30
        })

    # Detect "ter filho" scenario
    if any(word in pergunta_lower for word in ["ter filho", "ter um filho", "tiver filho", "tiver um filho", "ter bebe", "ter um bebe"]):
        escola_particular = "particular" in pergunta_lower or "privada" in pergunta_lower
        return (TipoCenario.TER_FILHO, {
            "escola_particular": escola_particular if escola_particular else True,
            "plano_saude": True
        })

    # Detect "atingir meta" / "1 milhao" scenario
    if any(word in pergunta_lower for word in ["atingir", "alcancar", "chegar"]) and any(word in pergunta_lower for word in ["milhao", "milhoes", "meta"]):
        match = re.search(r'(\d+)\s*(milhao|milhoes)', pergunta_lower)
        if match:
            valor = int(match.group(1)) * 1000000
        else:
            match = re.search(r'r?\$?\s*([\d.,]+)', pergunta_lower)
            if match:
                valor = float(match.group(1).replace('.', '').replace(',', '.'))
            else:
                valor = 1000000
        return (TipoCenario.ATINGIR_META, {"valor_meta": valor})

    # Detect "aposentadoria" scenario
    if any(word in pergunta_lower for word in ["aposentar", "aposentadoria", "parar de trabalhar"]):
        # Try to extract age
        match = re.search(r'(\d+)\s*anos', pergunta)
        idade_aposentadoria = int(match.group(1)) if match else 60
        return (TipoCenario.APOSENTADORIA, {
            "idade_atual": 35,  # Will be updated from user profile if available
            "idade_aposentadoria": idade_aposentadoria,
            "renda_desejada": None  # Will use current expenses as default
        })

    # Default to custom scenario
    return (TipoCenario.CUSTOM, {})


@scenarios_bp.route('/api/scenarios/stats', methods=['GET'])
@jwt_required()
def get_scenario_stats():
    """
    GET /api/scenarios/stats
    Returns statistics about user's scenario simulations.
    """
    try:
        user_id = get_jwt_identity()

        # Get all simulations
        simulations = ScenarioSimulation.query.filter_by(user_id=user_id).all()

        if not simulations:
            return jsonify({
                "success": True,
                "stats": {
                    "total_simulations": 0,
                    "by_type": {},
                    "avg_score_improvement": 0,
                    "most_used_scenario": None
                }
            }), 200

        # Calculate stats
        total = len(simulations)
        by_type = {}
        score_improvements = []

        for sim in simulations:
            # Count by type
            tipo = sim.tipo_cenario
            by_type[tipo] = by_type.get(tipo, 0) + 1

            # Calculate score improvements
            if sim.score_antes and sim.score_depois:
                score_improvements.append(sim.score_depois - sim.score_antes)

        # Find most used scenario type
        most_used = max(by_type.items(), key=lambda x: x[1])[0] if by_type else None

        # Calculate average score improvement
        avg_improvement = sum(score_improvements) / len(score_improvements) if score_improvements else 0

        return jsonify({
            "success": True,
            "stats": {
                "total_simulations": total,
                "by_type": by_type,
                "avg_score_improvement": round(avg_improvement, 2),
                "most_used_scenario": most_used,
                "simulations_with_positive_impact": len([s for s in score_improvements if s > 0]),
                "simulations_with_negative_impact": len([s for s in score_improvements if s < 0])
            }
        }), 200

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

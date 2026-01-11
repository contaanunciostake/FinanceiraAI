"""
Spending Anomalies API Routes

Endpoints for detecting and managing spending anomalies.
"""

from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from . import anomalies_bp
from models import Despesa, SpendingAnomaly
from database import db
from services import SpendingAnomalyDetector

# Initialize the anomaly detector
detector = SpendingAnomalyDetector()


@anomalies_bp.route('/', methods=['GET'])
@jwt_required()
def get_anomalies():
    """
    Lista todas as anomalias detectadas para o usuario.

    Query params:
    - reviewed: 'true'/'false' - filter by review status
    - severity: 'baixa'/'media'/'alta' - filter by severity
    - tipo: filter by anomaly type
    - limit: max number of results (default 50)
    - offset: pagination offset (default 0)
    """
    user_id = int(get_jwt_identity())

    # Build query
    query = SpendingAnomaly.query.filter_by(user_id=user_id)

    # Apply filters
    reviewed = request.args.get('reviewed')
    if reviewed is not None:
        query = query.filter_by(was_reviewed=(reviewed.lower() == 'true'))

    severity = request.args.get('severity')
    if severity:
        query = query.filter_by(severidade=severity)

    tipo = request.args.get('tipo')
    if tipo:
        query = query.filter_by(tipo=tipo)

    # Pagination
    limit = request.args.get('limit', 50, type=int)
    offset = request.args.get('offset', 0, type=int)

    # Order by creation date (newest first)
    query = query.order_by(SpendingAnomaly.created_at.desc())

    # Get total count before pagination
    total = query.count()

    # Apply pagination
    anomalies = query.offset(offset).limit(limit).all()

    return jsonify({
        "anomalies": [a.to_dict() for a in anomalies],
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": (offset + len(anomalies)) < total
    })


@anomalies_bp.route('/scan', methods=['POST'])
@jwt_required()
def scan_anomalies():
    """
    Dispara uma varredura de anomalias nos gastos do usuario.

    Request body (optional):
    - dias: number of days to analyze (default 90)
    - save: whether to save detected anomalies (default true)
    """
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}

    dias = data.get('dias', 90)
    save_anomalies = data.get('save', True)

    # Get user's expenses
    despesas = Despesa.query.filter_by(
        usuario_id=user_id,
        ativo=True
    ).all()

    if not despesas:
        return jsonify({
            "message": "Nenhuma despesa encontrada para analise",
            "anomalies": [],
            "total_analyzed": 0
        })

    # Convert to dict format for the detector
    despesas_data = [d.to_dict() for d in despesas]

    # Run anomaly detection
    detected = detector.analyze_user_spending(despesas_data, dias=dias)

    saved_count = 0
    saved_anomalies = []

    if save_anomalies and detected:
        for anomaly in detected:
            # Check if similar anomaly already exists (same expense, same type, recent)
            existing = None
            if anomaly.expense_id:
                existing = SpendingAnomaly.query.filter_by(
                    user_id=user_id,
                    expense_id=anomaly.expense_id,
                    tipo=anomaly.tipo
                ).first()

            if not existing:
                new_anomaly = SpendingAnomaly(
                    user_id=user_id,
                    expense_id=anomaly.expense_id,
                    tipo=anomaly.tipo,
                    severidade=anomaly.severidade,
                    descricao=anomaly.descricao,
                    valor_esperado=anomaly.valor_esperado,
                    valor_real=anomaly.valor_real,
                    categoria=anomaly.categoria,
                    desvio_percentual=anomaly.desvio_percentual
                )
                db.session.add(new_anomaly)
                saved_count += 1
                saved_anomalies.append(new_anomaly)

        if saved_count > 0:
            db.session.commit()

    # Get spending summary
    summary = detector.get_spending_summary(despesas_data, dias=dias)

    return jsonify({
        "message": f"Varredura concluida. {len(detected)} anomalias detectadas.",
        "anomalies": [a.to_dict() for a in detected],
        "saved_count": saved_count,
        "total_analyzed": len(despesas_data),
        "summary": summary
    })


@anomalies_bp.route('/<int:id>/review', methods=['PUT'])
@jwt_required()
def review_anomaly(id):
    """
    Marca uma anomalia como revisada.

    Request body (optional):
    - notes: user notes about the anomaly
    """
    user_id = int(get_jwt_identity())

    anomaly = SpendingAnomaly.query.filter_by(
        id=id,
        user_id=user_id
    ).first()

    if not anomaly:
        return jsonify({"error": "Anomalia nao encontrada"}), 404

    anomaly.was_reviewed = True
    anomaly.reviewed_at = datetime.utcnow()

    db.session.commit()

    return jsonify({
        "message": "Anomalia marcada como revisada",
        "anomaly": anomaly.to_dict()
    })


@anomalies_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_anomaly_stats():
    """
    Retorna estatisticas sobre anomalias do usuario.

    Query params:
    - dias: period to analyze (default 30)
    """
    user_id = int(get_jwt_identity())
    dias = request.args.get('dias', 30, type=int)

    from datetime import timedelta
    cutoff = datetime.utcnow() - timedelta(days=dias)

    # Get anomalies in period
    anomalies = SpendingAnomaly.query.filter(
        SpendingAnomaly.user_id == user_id,
        SpendingAnomaly.created_at >= cutoff
    ).all()

    # Calculate statistics
    total = len(anomalies)
    reviewed = sum(1 for a in anomalies if a.was_reviewed)
    pending = total - reviewed

    # By severity
    by_severity = {
        "baixa": 0,
        "media": 0,
        "alta": 0
    }
    for a in anomalies:
        if a.severidade in by_severity:
            by_severity[a.severidade] += 1

    # By type
    by_type = {}
    for a in anomalies:
        if a.tipo not in by_type:
            by_type[a.tipo] = 0
        by_type[a.tipo] += 1

    # By category
    by_category = {}
    for a in anomalies:
        if a.categoria:
            if a.categoria not in by_category:
                by_category[a.categoria] = 0
            by_category[a.categoria] += 1

    # Total value of anomalous spending
    total_valor_anomalo = sum(
        a.valor_real for a in anomalies if a.valor_real
    )

    # Average deviation
    desvios = [a.desvio_percentual for a in anomalies if a.desvio_percentual]
    avg_desvio = sum(desvios) / len(desvios) if desvios else 0

    return jsonify({
        "periodo_dias": dias,
        "total_anomalias": total,
        "revisadas": reviewed,
        "pendentes": pending,
        "por_severidade": by_severity,
        "por_tipo": by_type,
        "por_categoria": by_category,
        "valor_total_anomalo": total_valor_anomalo,
        "desvio_medio_percentual": round(avg_desvio, 2)
    })


@anomalies_bp.route('/report', methods=['GET'])
@jwt_required()
def get_anomaly_report():
    """
    Gera um relatorio completo de anomalias com insights de IA.

    Query params:
    - dias: period to analyze (default 90)
    """
    user_id = int(get_jwt_identity())
    dias = request.args.get('dias', 90, type=int)

    # Get user's expenses
    despesas = Despesa.query.filter_by(
        usuario_id=user_id,
        ativo=True
    ).all()

    if not despesas:
        return jsonify({
            "report": "Nenhuma despesa encontrada para gerar relatorio.",
            "summary": {},
            "anomalies": []
        })

    despesas_data = [d.to_dict() for d in despesas]

    # Detect anomalies
    detected = detector.analyze_user_spending(despesas_data, dias=dias)

    # Generate AI report
    report = detector.generate_ai_report(despesas_data, detected, dias=dias)

    # Get summary
    summary = detector.get_spending_summary(despesas_data, dias=dias)

    return jsonify({
        "report": report,
        "summary": summary,
        "anomalies": [a.to_dict() for a in detected],
        "periodo_dias": dias
    })


@anomalies_bp.route('/bulk-review', methods=['PUT'])
@jwt_required()
def bulk_review_anomalies():
    """
    Marca multiplas anomalias como revisadas.

    Request body:
    - ids: list of anomaly IDs to mark as reviewed
    """
    user_id = int(get_jwt_identity())
    data = request.get_json()

    if not data or 'ids' not in data:
        return jsonify({"error": "Lista de IDs e obrigatoria"}), 400

    ids = data['ids']
    if not isinstance(ids, list):
        return jsonify({"error": "IDs deve ser uma lista"}), 400

    # Update all matching anomalies
    updated = SpendingAnomaly.query.filter(
        SpendingAnomaly.id.in_(ids),
        SpendingAnomaly.user_id == user_id
    ).update({
        "was_reviewed": True,
        "reviewed_at": datetime.utcnow()
    }, synchronize_session=False)

    db.session.commit()

    return jsonify({
        "message": f"{updated} anomalias marcadas como revisadas",
        "updated_count": updated
    })


@anomalies_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_anomaly(id):
    """
    Remove uma anomalia (geralmente falsos positivos).
    """
    user_id = int(get_jwt_identity())

    anomaly = SpendingAnomaly.query.filter_by(
        id=id,
        user_id=user_id
    ).first()

    if not anomaly:
        return jsonify({"error": "Anomalia nao encontrada"}), 404

    db.session.delete(anomaly)
    db.session.commit()

    return jsonify({
        "message": "Anomalia removida com sucesso"
    })


@anomalies_bp.route('/unreviewed-count', methods=['GET'])
@jwt_required()
def get_unreviewed_count():
    """
    Retorna a contagem de anomalias nao revisadas (para badges/notificacoes).
    """
    user_id = int(get_jwt_identity())

    count = SpendingAnomaly.query.filter_by(
        user_id=user_id,
        was_reviewed=False
    ).count()

    # Count by severity
    alta = SpendingAnomaly.query.filter_by(
        user_id=user_id,
        was_reviewed=False,
        severidade='alta'
    ).count()

    media = SpendingAnomaly.query.filter_by(
        user_id=user_id,
        was_reviewed=False,
        severidade='media'
    ).count()

    return jsonify({
        "total": count,
        "alta": alta,
        "media": media,
        "baixa": count - alta - media
    })

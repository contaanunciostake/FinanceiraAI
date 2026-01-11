"""
Market Alerts Routes
Rotas para gerenciamento de alertas de mercado e monitoramento de carteira.
"""

from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from . import market_alerts_bp
from models import MarketAlert, MonitoringStatus, Investimento
from database import db
from services import MarketIntelligenceAgent

# Instancia do agente de inteligencia de mercado
agent = MarketIntelligenceAgent()


@market_alerts_bp.route('/alerts', methods=['GET'])
@jwt_required()
def get_alerts():
    """
    Lista alertas de mercado do usuario.

    Query params:
        - tipo: Filtrar por tipo (alta, queda, oportunidade, risco, tendencia, benchmark)
        - unread_only: Se true, retorna apenas alertas nao lidos
        - limit: Numero maximo de alertas (default 50)
        - offset: Offset para paginacao
    """
    user_id = int(get_jwt_identity())

    # Parametros de query
    tipo = request.args.get('tipo')
    unread_only = request.args.get('unread_only', 'false').lower() == 'true'
    limit = min(int(request.args.get('limit', 50)), 100)
    offset = int(request.args.get('offset', 0))

    # Construir query
    query = MarketAlert.query.filter_by(user_id=user_id)

    if tipo:
        query = query.filter_by(tipo=tipo)

    if unread_only:
        query = query.filter_by(was_read=False)

    # Ordenar por prioridade (desc) e data (desc)
    query = query.order_by(
        MarketAlert.prioridade.desc(),
        MarketAlert.created_at.desc()
    )

    # Contar total
    total = query.count()

    # Aplicar paginacao
    alerts = query.offset(offset).limit(limit).all()

    # Contar alertas nao lidos
    unread_count = MarketAlert.query.filter_by(
        user_id=user_id,
        was_read=False
    ).count()

    return jsonify({
        "alerts": [alert.to_dict() for alert in alerts],
        "total": total,
        "unread_count": unread_count,
        "limit": limit,
        "offset": offset
    })


@market_alerts_bp.route('/alerts/<int:alert_id>/read', methods=['PUT'])
@jwt_required()
def mark_alert_read(alert_id):
    """Marca um alerta como lido"""
    user_id = int(get_jwt_identity())

    alert = MarketAlert.query.filter_by(id=alert_id, user_id=user_id).first()

    if not alert:
        return jsonify({"error": "Alerta nao encontrado"}), 404

    alert.was_read = True
    db.session.commit()

    return jsonify({
        "message": "Alerta marcado como lido",
        "alert": alert.to_dict()
    })


@market_alerts_bp.route('/alerts/read-all', methods=['PUT'])
@jwt_required()
def mark_all_alerts_read():
    """Marca todos os alertas do usuario como lidos"""
    user_id = int(get_jwt_identity())

    updated = MarketAlert.query.filter_by(
        user_id=user_id,
        was_read=False
    ).update({"was_read": True})

    db.session.commit()

    return jsonify({
        "message": f"{updated} alertas marcados como lidos",
        "count": updated
    })


@market_alerts_bp.route('/alerts/<int:alert_id>', methods=['DELETE'])
@jwt_required()
def delete_alert(alert_id):
    """Remove um alerta"""
    user_id = int(get_jwt_identity())

    alert = MarketAlert.query.filter_by(id=alert_id, user_id=user_id).first()

    if not alert:
        return jsonify({"error": "Alerta nao encontrado"}), 404

    db.session.delete(alert)
    db.session.commit()

    return jsonify({"message": "Alerta removido com sucesso"})


@market_alerts_bp.route('/portfolio-analysis', methods=['GET'])
@jwt_required()
def get_portfolio_analysis():
    """
    Analise completa da carteira com comparativo de benchmarks.
    Inclui performance por ativo, distribuicao e comparacao com IBOV/CDI.
    """
    user_id = int(get_jwt_identity())

    # Obter comparativo com benchmarks
    comparativo = agent.comparar_benchmark(user_id)

    if comparativo.get("status") == "sem_investimentos":
        return jsonify(comparativo), 404

    # Buscar investimentos para detalhes
    investimentos = Investimento.query.filter_by(usuario_id=user_id).all()

    # Atualizar cotacoes e calcular performance individual
    ativos_detalhados = []
    for inv in investimentos:
        try:
            cotacao = agent.analyzer.buscar_cotacao(inv.ticker)
            preco_atual = cotacao.get('preco', inv.preco_atual)

            valor_atual = inv.quantidade_cotas * preco_atual
            lucro = valor_atual - inv.valor_investido
            roi = (lucro / inv.valor_investido * 100) if inv.valor_investido > 0 else 0

            ativos_detalhados.append({
                "id": inv.id,
                "ticker": inv.ticker,
                "nome": inv.nome,
                "tipo": inv.tipo,
                "quantidade": inv.quantidade_cotas,
                "preco_medio": inv.preco_medio,
                "preco_atual": preco_atual,
                "variacao_dia": cotacao.get('variacao', 0),
                "valor_investido": inv.valor_investido,
                "valor_atual": round(valor_atual, 2),
                "lucro_prejuizo": round(lucro, 2),
                "roi_percentual": round(roi, 2)
            })
        except Exception as e:
            print(f"Erro ao analisar {inv.ticker}: {e}")
            continue

    # Ordenar por ROI
    ativos_detalhados.sort(key=lambda x: x['roi_percentual'], reverse=True)

    return jsonify({
        "analise": comparativo,
        "ativos": ativos_detalhados,
        "total_ativos": len(ativos_detalhados),
        "melhores_performers": ativos_detalhados[:3] if len(ativos_detalhados) >= 3 else ativos_detalhados,
        "piores_performers": ativos_detalhados[-3:] if len(ativos_detalhados) >= 3 else [],
        "data_analise": datetime.utcnow().isoformat()
    })


@market_alerts_bp.route('/trends', methods=['GET'])
@jwt_required()
def get_market_trends():
    """
    Resumo de tendencias de mercado e sentimento geral.
    """
    user_id = int(get_jwt_identity())

    # Obter resumo geral do mercado
    resumo = agent.obter_resumo_mercado()

    # Analisar tendencias dos ativos do usuario
    investimentos = Investimento.query.filter_by(usuario_id=user_id).all()

    tendencias_carteira = []
    for inv in investimentos:
        try:
            tendencia = agent.analisar_tendencia(inv.ticker, "1mo")
            if tendencia.get("status") != "dados_insuficientes":
                tendencias_carteira.append({
                    "ticker": inv.ticker,
                    "nome": inv.nome,
                    "tendencia": tendencia.get("tendencia"),
                    "variacao_periodo": tendencia.get("metricas", {}).get("variacao_percentual", 0),
                    "volatilidade": tendencia.get("metricas", {}).get("volatilidade", 0)
                })
        except Exception:
            continue

    # Classificar ativos por tendencia
    em_alta = [t for t in tendencias_carteira if t["tendencia"] == "alta"]
    em_baixa = [t for t in tendencias_carteira if t["tendencia"] == "baixa"]
    laterais = [t for t in tendencias_carteira if t["tendencia"] == "lateral"]

    return jsonify({
        "mercado_geral": resumo,
        "tendencias_carteira": tendencias_carteira,
        "resumo_carteira": {
            "ativos_em_alta": len(em_alta),
            "ativos_em_baixa": len(em_baixa),
            "ativos_laterais": len(laterais),
            "total_analisados": len(tendencias_carteira)
        },
        "ativos_alta": em_alta,
        "ativos_baixa": em_baixa,
        "data_analise": datetime.utcnow().isoformat()
    })


@market_alerts_bp.route('/trends/<ticker>', methods=['GET'])
@jwt_required()
def get_ticker_trend(ticker):
    """
    Analise de tendencia para um ticker especifico.

    Query params:
        - periodo: Periodo de analise (1d, 5d, 1mo, 3mo, 6mo, 1y)
    """
    periodo = request.args.get('periodo', '1mo')

    # Validar periodo
    periodos_validos = ['1d', '5d', '1mo', '3mo', '6mo', '1y']
    if periodo not in periodos_validos:
        return jsonify({
            "error": f"Periodo invalido. Use: {', '.join(periodos_validos)}"
        }), 400

    tendencia = agent.analisar_tendencia(ticker.upper(), periodo)

    return jsonify(tendencia)


@market_alerts_bp.route('/monitor/start', methods=['POST'])
@jwt_required()
def start_monitoring():
    """
    Inicia monitoramento automatico da carteira.

    Body (opcional):
        - interval_minutes: Intervalo entre verificacoes (default 30, min 5, max 1440)
    """
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}

    # Validar intervalo
    interval = data.get('interval_minutes', 30)
    interval = max(5, min(1440, int(interval)))  # Entre 5 min e 24 horas

    # Verificar se usuario tem investimentos
    investimentos_count = Investimento.query.filter_by(usuario_id=user_id).count()
    if investimentos_count == 0:
        return jsonify({
            "error": "Voce precisa ter investimentos cadastrados para ativar o monitoramento"
        }), 400

    # Criar ou atualizar status de monitoramento
    status = MonitoringStatus.query.filter_by(user_id=user_id).first()

    if not status:
        status = MonitoringStatus(
            user_id=user_id,
            is_active=True,
            interval_minutes=interval,
            next_check=datetime.utcnow() + timedelta(minutes=interval)
        )
        db.session.add(status)
    else:
        status.is_active = True
        status.interval_minutes = interval
        status.next_check = datetime.utcnow() + timedelta(minutes=interval)

    db.session.commit()

    # Executar verificacao inicial
    resultado_inicial = agent.monitorar_carteira(user_id)

    return jsonify({
        "message": "Monitoramento ativado com sucesso",
        "status": status.to_dict(),
        "verificacao_inicial": resultado_inicial,
        "proxima_verificacao": status.next_check.isoformat()
    })


@market_alerts_bp.route('/monitor/stop', methods=['POST'])
@jwt_required()
def stop_monitoring():
    """Para o monitoramento automatico da carteira"""
    user_id = int(get_jwt_identity())

    status = MonitoringStatus.query.filter_by(user_id=user_id).first()

    if not status:
        return jsonify({
            "message": "Monitoramento nao estava ativo"
        })

    status.is_active = False
    status.next_check = None
    db.session.commit()

    return jsonify({
        "message": "Monitoramento desativado",
        "status": status.to_dict()
    })


@market_alerts_bp.route('/monitor/status', methods=['GET'])
@jwt_required()
def get_monitoring_status():
    """Obtem status atual do monitoramento"""
    user_id = int(get_jwt_identity())

    status = MonitoringStatus.query.filter_by(user_id=user_id).first()

    if not status:
        return jsonify({
            "is_active": False,
            "message": "Monitoramento nunca foi ativado"
        })

    # Contar alertas recentes (ultimas 24h)
    alertas_24h = MarketAlert.query.filter(
        MarketAlert.user_id == user_id,
        MarketAlert.created_at >= datetime.utcnow() - timedelta(hours=24)
    ).count()

    return jsonify({
        "status": status.to_dict(),
        "alertas_ultimas_24h": alertas_24h,
        "monitoramento_ativo": status.is_active
    })


@market_alerts_bp.route('/monitor/check-now', methods=['POST'])
@jwt_required()
def check_now():
    """Executa verificacao manual imediata da carteira"""
    user_id = int(get_jwt_identity())

    resultado = agent.monitorar_carteira(user_id)

    return jsonify({
        "message": "Verificacao executada",
        "resultado": resultado
    })


@market_alerts_bp.route('/alerts/summary', methods=['GET'])
@jwt_required()
def get_alerts_summary():
    """
    Resumo dos alertas do usuario.
    Util para dashboard e notificacoes.
    """
    user_id = int(get_jwt_identity())

    # Contar por tipo
    tipos = ['alta', 'queda', 'oportunidade', 'risco', 'tendencia', 'benchmark']
    contagem_por_tipo = {}

    for tipo in tipos:
        contagem_por_tipo[tipo] = MarketAlert.query.filter_by(
            user_id=user_id,
            tipo=tipo
        ).count()

    # Contagens gerais
    total = MarketAlert.query.filter_by(user_id=user_id).count()
    nao_lidos = MarketAlert.query.filter_by(user_id=user_id, was_read=False).count()
    alta_prioridade = MarketAlert.query.filter_by(user_id=user_id, prioridade=3, was_read=False).count()

    # Ultimos 3 alertas nao lidos
    ultimos = MarketAlert.query.filter_by(
        user_id=user_id,
        was_read=False
    ).order_by(
        MarketAlert.prioridade.desc(),
        MarketAlert.created_at.desc()
    ).limit(3).all()

    return jsonify({
        "total": total,
        "nao_lidos": nao_lidos,
        "alta_prioridade": alta_prioridade,
        "por_tipo": contagem_por_tipo,
        "ultimos_alertas": [a.to_dict() for a in ultimos],
        "requer_atencao": alta_prioridade > 0
    })

from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from . import mercadopago_bp
from services import MercadoPagoMonitor, PushNotificationService, ExpenseClassifier
from database import db
from models import Despesa, Usuario, PushSubscription
from datetime import datetime
import os
import hmac
import hashlib

# Initialize AI expense classifier
expense_classifier = ExpenseClassifier()

@mercadopago_bp.route('/transacoes', methods=['GET'])
@jwt_required()
def get_transacoes():
    """Lista transacoes do Mercado Pago"""
    dias = request.args.get('dias', 30, type=int)

    monitor = MercadoPagoMonitor()
    transacoes = monitor.buscar_transacoes(dias)

    return jsonify(transacoes)

@mercadopago_bp.route('/sincronizar', methods=['POST'])
@jwt_required()
def sincronizar():
    """Sincroniza transacoes com o banco de dados"""
    user_id = int(get_jwt_identity())

    monitor = MercadoPagoMonitor()
    resultado = monitor.sincronizar_despesas(db.session, user_id)

    return jsonify(resultado)

@mercadopago_bp.route('/saldo', methods=['GET'])
@jwt_required()
def get_saldo():
    """Obtem saldo da conta Mercado Pago"""
    monitor = MercadoPagoMonitor()
    saldo = monitor.obter_saldo()

    return jsonify(saldo)

@mercadopago_bp.route('/categorizar', methods=['POST'])
@jwt_required()
def categorizar():
    """
    Categoriza uma descricao de gasto usando IA.

    Request body:
    {
        "descricao": "Descricao do gasto",
        "valor": 100.00 (opcional, melhora a classificacao)
    }

    Response:
    {
        "categoria": "alimentacao",
        "subcategoria": "delivery",
        "confianca": 0.95,
        "recorrente": false,
        "tipo_sugerido": "variavel",
        "tags": ["ifood", "almoco"]
    }
    """
    user_id = int(get_jwt_identity())
    data = request.get_json()
    descricao = data.get('descricao', '')
    valor = data.get('valor', 0)

    if not descricao:
        return jsonify({"error": "Campo descricao e obrigatorio"}), 400

    # Get user history for better classification
    historico = Despesa.query.filter_by(
        usuario_id=user_id,
        ativo=True
    ).order_by(Despesa.data.desc()).limit(30).all()

    historico_dicts = [d.to_dict() for d in historico]

    # Use AI classifier
    result = expense_classifier.classify(
        descricao=descricao,
        valor=float(valor) if valor else 0,
        origem="mercadopago",
        historico_usuario=historico_dicts
    )

    return jsonify(result.to_dict())


# ==================== WEBHOOK ENDPOINTS ====================

@mercadopago_bp.route('/webhook', methods=['POST'])
def webhook():
    """
    Recebe notificacoes em tempo real do Mercado Pago.
    Documentacao: https://www.mercadopago.com.br/developers/pt/docs/your-integrations/notifications/webhooks
    """
    # Verificar assinatura do webhook (opcional mas recomendado)
    signature = request.headers.get('x-signature')
    request_id = request.headers.get('x-request-id')

    data = request.get_json()

    if not data:
        return jsonify({"status": "ignored", "reason": "no data"}), 200

    action = data.get('action')
    event_type = data.get('type')

    print(f"[WEBHOOK] Recebido: type={event_type}, action={action}")
    print(f"[WEBHOOK] Data: {data}")

    # Processar apenas eventos de pagamento
    if event_type == 'payment':
        payment_id = data.get('data', {}).get('id')
        if payment_id:
            processar_pagamento_webhook(payment_id)

    # Mercado Pago espera resposta 200 para confirmar recebimento
    return jsonify({"status": "received"}), 200


def processar_pagamento_webhook(payment_id: str):
    """Processa um pagamento recebido via webhook"""
    from models import Cliente, Cobranca, Receita
    from routes.clientes import gerar_cobrancas_cliente

    monitor = MercadoPagoMonitor()
    push_service = PushNotificationService()

    try:
        if not monitor.sdk:
            print(f"[WEBHOOK] SDK nao configurado, ignorando payment_id={payment_id}")
            return

        result = monitor.sdk.payment().get(payment_id)

        if result["status"] != 200:
            print(f"[WEBHOOK] Erro ao buscar pagamento: {result}")
            return

        pagamento = result["response"]
        valor = float(pagamento.get("transaction_amount", 0))
        status = pagamento.get("status")
        descricao = pagamento.get("description", "")
        mercadopago_id = str(payment_id)

        print(f"[WEBHOOK] Pagamento: valor={valor}, status={status}, descricao={descricao}")

        if status != "approved":
            print(f"[WEBHOOK] Pagamento nao aprovado, status={status}")
            return

        # ========== VERIFICAR SE E PAGAMENTO DE CLIENTE ==========
        # Procurar cliente pelo identificador PIX na descricao
        cliente_encontrado = None
        if descricao:
            # Buscar cliente com pix_identificador na descricao
            clientes = db.session.query(Cliente).filter(
                Cliente.status == 'analise',
                Cliente.pix_identificador.isnot(None)
            ).all()

            for cliente in clientes:
                if cliente.pix_identificador and cliente.pix_identificador in descricao.upper():
                    cliente_encontrado = cliente
                    break

        if cliente_encontrado:
            print(f"[WEBHOOK] Cliente encontrado para auto-aprovacao: {cliente_encontrado.nome}")
            processar_pagamento_cliente(cliente_encontrado, valor, mercadopago_id, push_service)
            return

        # ========== VERIFICAR SE E PAGAMENTO DE COBRANCA ==========
        # Buscar cobranca pendente pelo valor e descricao
        cobranca = db.session.query(Cobranca).filter(
            Cobranca.status == 'pendente',
            Cobranca.valor == valor
        ).first()

        if cobranca:
            print(f"[WEBHOOK] Cobranca encontrada: {cobranca.descricao}")
            cobranca.status = 'pago'
            cobranca.data_pagamento = datetime.utcnow()
            cobranca.valor_pago = valor
            cobranca.mercadopago_id = mercadopago_id
            db.session.commit()

            # Notificar
            push_service.enviar_para_usuario(
                db.session,
                cobranca.usuario_id,
                {
                    "title": "Pagamento Recebido!",
                    "body": f"Cliente pagou R${valor:.2f} - {cobranca.cliente.nome}",
                    "icon": "/icons/icon-192.png",
                    "data": {"tipo": "cobranca_paga", "cobranca_id": cobranca.id}
                }
            )
            return

        # ========== PAGAMENTO GENERICO (DESPESA) ==========
        existente = db.session.query(Despesa).filter_by(mercadopago_id=mercadopago_id).first()
        if existente:
            print(f"[WEBHOOK] Despesa ja existe: {mercadopago_id}")
            return

        usuario = db.session.query(Usuario).first()
        if not usuario:
            print("[WEBHOOK] Nenhum usuario encontrado")
            return

        # Use AI classification for better categorization
        data_pagamento = pagamento.get("date_approved") or pagamento.get("date_created")
        if data_pagamento:
            data_pagamento = datetime.fromisoformat(data_pagamento.replace("Z", "+00:00"))
        else:
            data_pagamento = datetime.utcnow()

        # Get user's expense history for pattern detection
        historico = db.session.query(Despesa).filter_by(
            usuario_id=usuario.id,
            ativo=True
        ).order_by(Despesa.data.desc()).limit(30).all()

        historico_dicts = [d.to_dict() for d in historico]

        # Classify using AI
        classification = expense_classifier.classify(
            descricao=descricao or "Pagamento Mercado Pago",
            valor=abs(valor),
            data=data_pagamento,
            origem="mercadopago_webhook",
            historico_usuario=historico_dicts
        )

        despesa = Despesa(
            categoria=classification.categoria,
            descricao=descricao or "Pagamento Mercado Pago",
            valor=abs(valor),
            tipo=classification.tipo_sugerido,
            data=data_pagamento,
            origem="mercadopago_webhook",
            mercadopago_id=mercadopago_id,
            usuario_id=usuario.id
        )

        db.session.add(despesa)
        db.session.commit()

        print(f"[WEBHOOK] Despesa criada com IA: {despesa.id} - {descricao} - R${valor} - Categoria: {classification.categoria} (confianca: {classification.confianca:.2f})")

        saldo_mp = monitor.obter_saldo()
        saldo_restante = saldo_mp.get("disponivel", 0)

        push_service.notificar_nova_despesa(
            db.session,
            usuario.id,
            {
                "id": despesa.id,
                "descricao": descricao,
                "valor": abs(valor),
                "categoria": classification.categoria,
                "subcategoria": classification.subcategoria,
                "confianca_ia": classification.confianca,
                "recorrente": classification.recorrente,
                "data": data_pagamento.isoformat()
            },
            saldo_restante
        )

    except Exception as e:
        print(f"[WEBHOOK] Erro ao processar pagamento: {e}")
        import traceback
        traceback.print_exc()


def processar_pagamento_cliente(cliente, valor, mercadopago_id, push_service):
    """Processa pagamento de implementacao de cliente e auto-aprova"""
    from models import Receita
    from routes.clientes import gerar_cobrancas_cliente

    try:
        # Verificar se o valor bate com a implementacao
        if valor >= cliente.valor_implementacao * 0.9:  # Aceita ate 10% de diferenca
            # Auto-aprovar cliente
            cliente.status = 'aprovado'
            cliente.data_aprovacao = datetime.utcnow()
            cliente.data_inicio = datetime.utcnow()
            cliente.implementacao_paga = True
            cliente.valor_pago_implementacao = valor
            cliente.data_pagamento_implementacao = datetime.utcnow()
            cliente.mercadopago_id_implementacao = mercadopago_id

            # Criar receita da implementacao
            receita_impl = Receita(
                descricao=f"Implementacao - {cliente.nome}",
                valor_bruto=valor,
                imposto=0.05,
                tipo="unica",
                data_inicio=datetime.utcnow(),
                usuario_id=cliente.usuario_id
            )
            db.session.add(receita_impl)

            # Criar receita mensal se tiver mensalidade
            if cliente.valor_mensalidade > 0:
                receita_mensal = Receita(
                    descricao=f"Mensalidade - {cliente.nome}",
                    valor_bruto=cliente.valor_mensalidade,
                    imposto=0.05,
                    tipo="mensal",
                    data_inicio=cliente.data_inicio,
                    usuario_id=cliente.usuario_id
                )
                db.session.add(receita_mensal)

            # Gerar cobrancas dos proximos 12 meses
            gerar_cobrancas_cliente(cliente, cliente.usuario_id, 12)

            db.session.commit()

            print(f"[WEBHOOK] Cliente auto-aprovado: {cliente.nome}")

            # Notificar
            push_service.enviar_para_usuario(
                db.session,
                cliente.usuario_id,
                {
                    "title": "Novo Cliente Aprovado!",
                    "body": f"{cliente.nome} pagou R${valor:.2f} e foi aprovado automaticamente!",
                    "icon": "/icons/icon-192.png",
                    "data": {"tipo": "cliente_aprovado", "cliente_id": cliente.id}
                }
            )
        else:
            # Valor nao bate, apenas registra pagamento parcial
            cliente.valor_pago_implementacao = (cliente.valor_pago_implementacao or 0) + valor
            db.session.commit()

            print(f"[WEBHOOK] Pagamento parcial de cliente: {cliente.nome}, valor={valor}")

            push_service.enviar_para_usuario(
                db.session,
                cliente.usuario_id,
                {
                    "title": "Pagamento Parcial Recebido",
                    "body": f"{cliente.nome} pagou R${valor:.2f}. Faltam R${cliente.valor_implementacao - cliente.valor_pago_implementacao:.2f}",
                    "icon": "/icons/icon-192.png",
                    "data": {"tipo": "pagamento_parcial", "cliente_id": cliente.id}
                }
            )

    except Exception as e:
        print(f"[WEBHOOK] Erro ao processar pagamento de cliente: {e}")
        import traceback
        traceback.print_exc()


# ==================== PUSH SUBSCRIPTION ENDPOINTS ====================

@mercadopago_bp.route('/push/subscribe', methods=['POST'])
@jwt_required()
def subscribe_push():
    """Registra uma subscription de push notification"""
    user_id = int(get_jwt_identity())
    data = request.get_json()

    endpoint = data.get('endpoint')
    keys = data.get('keys', {})
    p256dh = keys.get('p256dh')
    auth = keys.get('auth')

    if not all([endpoint, p256dh, auth]):
        return jsonify({"error": "Dados incompletos"}), 400

    # Verificar se ja existe
    existente = db.session.query(PushSubscription).filter_by(
        usuario_id=user_id,
        endpoint=endpoint
    ).first()

    if existente:
        existente.ativo = True
        existente.p256dh_key = p256dh
        existente.auth_key = auth
    else:
        subscription = PushSubscription(
            usuario_id=user_id,
            endpoint=endpoint,
            p256dh_key=p256dh,
            auth_key=auth,
            ativo=True
        )
        db.session.add(subscription)

    db.session.commit()

    return jsonify({"status": "subscribed"})


@mercadopago_bp.route('/push/unsubscribe', methods=['POST'])
@jwt_required()
def unsubscribe_push():
    """Remove uma subscription de push notification"""
    user_id = int(get_jwt_identity())
    data = request.get_json()
    endpoint = data.get('endpoint')

    if endpoint:
        sub = db.session.query(PushSubscription).filter_by(
            usuario_id=user_id,
            endpoint=endpoint
        ).first()
        if sub:
            sub.ativo = False
            db.session.commit()

    return jsonify({"status": "unsubscribed"})


@mercadopago_bp.route('/push/vapid-key', methods=['GET'])
def get_vapid_key():
    """Retorna a chave publica VAPID para o frontend"""
    vapid_public_key = os.getenv('VAPID_PUBLIC_KEY', '')
    return jsonify({"publicKey": vapid_public_key})


@mercadopago_bp.route('/push/test', methods=['POST'])
@jwt_required()
def test_push():
    """Envia uma notificacao de teste"""
    user_id = int(get_jwt_identity())
    push_service = PushNotificationService()

    enviados = push_service.enviar_para_usuario(
        db.session,
        user_id,
        {
            "title": "Teste de Notificacao",
            "body": "Se voce esta vendo isso, as notificacoes estao funcionando!",
            "icon": "/icons/icon-192.png",
            "data": {"tipo": "teste"}
        }
    )

    return jsonify({"enviados": enviados})

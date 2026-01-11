from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from . import clientes_bp
from models import Cliente, Cobranca, Receita
from database import db
import uuid

@clientes_bp.route('/', methods=['GET'])
@jwt_required()
def get_clientes():
    """Lista todos os clientes"""
    user_id = int(get_jwt_identity())
    status = request.args.get('status')  # analise, aprovado, rejeitado, cancelado
    apenas_ativos = request.args.get('ativos', 'true').lower() == 'true'
    incluir_metas = request.args.get('metas', 'true').lower() == 'true'

    query = Cliente.query.filter_by(usuario_id=user_id)

    if status:
        query = query.filter_by(status=status)

    if apenas_ativos:
        query = query.filter_by(ativo=True)

    if not incluir_metas:
        query = query.filter_by(is_meta=False)

    clientes = query.order_by(Cliente.created_at.desc()).all()

    return jsonify([c.to_dict() for c in clientes])


@clientes_bp.route('/em-analise', methods=['GET'])
@jwt_required()
def get_clientes_em_analise():
    """Lista clientes aguardando aprovacao"""
    user_id = int(get_jwt_identity())

    clientes = Cliente.query.filter_by(
        usuario_id=user_id,
        status='analise',
        is_meta=False
    ).order_by(Cliente.created_at.desc()).all()

    return jsonify([c.to_dict() for c in clientes])


@clientes_bp.route('/', methods=['POST'])
@jwt_required()
def create_cliente():
    """Cria novo cliente (entra em analise por padrao)"""
    user_id = int(get_jwt_identity())
    data = request.get_json()

    if not data.get('nome'):
        return jsonify({"error": "Nome e obrigatorio"}), 400

    # Gerar identificador unico para PIX
    pix_identificador = f"CLI{uuid.uuid4().hex[:8].upper()}"

    cliente = Cliente(
        nome=data['nome'],
        email=data.get('email'),
        telefone=data.get('telefone'),
        cnpj_cpf=data.get('cnpj_cpf'),
        valor_implementacao=data.get('valor_implementacao', 0),
        valor_mensalidade=data.get('valor_mensalidade', 0),
        dia_vencimento=data.get('dia_vencimento', 10),
        status=data.get('status', 'analise'),  # Padrao: analise
        pix_identificador=pix_identificador,
        observacoes=data.get('observacoes'),
        ativo=True,
        is_meta=data.get('is_meta', False),
        usuario_id=user_id
    )

    db.session.add(cliente)
    db.session.commit()

    return jsonify({
        "message": "Cliente criado em analise",
        "cliente": cliente.to_dict(),
        "pix_identificador": pix_identificador,
        "instrucao": f"Use o identificador {pix_identificador} na descricao do PIX para aprovacao automatica"
    }), 201


@clientes_bp.route('/<int:id>', methods=['PUT'])
@jwt_required()
def update_cliente(id):
    """Atualiza cliente"""
    user_id = int(get_jwt_identity())
    cliente = Cliente.query.filter_by(id=id, usuario_id=user_id).first()

    if not cliente:
        return jsonify({"error": "Cliente nao encontrado"}), 404

    data = request.get_json()

    campos = ['nome', 'email', 'telefone', 'cnpj_cpf', 'valor_implementacao',
              'valor_mensalidade', 'dia_vencimento', 'ativo', 'is_meta', 'observacoes']

    for field in campos:
        if field in data:
            setattr(cliente, field, data[field])

    if 'data_inicio' in data:
        cliente.data_inicio = datetime.fromisoformat(data['data_inicio']) if data['data_inicio'] else None

    db.session.commit()

    return jsonify(cliente.to_dict())


@clientes_bp.route('/<int:id>/aprovar', methods=['POST'])
@jwt_required()
def aprovar_cliente(id):
    """Aprova cliente manualmente e gera cobrancas"""
    user_id = int(get_jwt_identity())
    cliente = Cliente.query.filter_by(id=id, usuario_id=user_id).first()

    if not cliente:
        return jsonify({"error": "Cliente nao encontrado"}), 404

    if cliente.status == 'aprovado':
        return jsonify({"error": "Cliente ja esta aprovado"}), 400

    data = request.get_json() or {}

    # Aprovar cliente
    cliente.status = 'aprovado'
    cliente.data_aprovacao = datetime.now()
    cliente.data_inicio = datetime.now()

    # Marcar implementacao como paga (se especificado)
    if data.get('implementacao_paga', False):
        cliente.implementacao_paga = True
        cliente.valor_pago_implementacao = cliente.valor_implementacao
        cliente.data_pagamento_implementacao = datetime.now()

    db.session.commit()

    # Gerar cobrancas dos proximos meses
    meses_gerar = data.get('meses_gerar', 12)
    cobrancas_criadas = gerar_cobrancas_cliente(cliente, user_id, meses_gerar)

    # Criar receita se implementacao foi paga
    if cliente.implementacao_paga and cliente.valor_implementacao > 0:
        receita_impl = Receita(
            descricao=f"Implementacao - {cliente.nome}",
            valor_bruto=cliente.valor_implementacao,
            imposto=0.05,
            tipo="unica",
            data_inicio=datetime.now(),
            usuario_id=user_id
        )
        db.session.add(receita_impl)

    # Criar receita mensal
    if cliente.valor_mensalidade > 0:
        receita_mensal = Receita(
            descricao=f"Mensalidade - {cliente.nome}",
            valor_bruto=cliente.valor_mensalidade,
            imposto=0.05,
            tipo="mensal",
            data_inicio=cliente.data_inicio,
            usuario_id=user_id
        )
        db.session.add(receita_mensal)

    db.session.commit()

    return jsonify({
        "message": "Cliente aprovado com sucesso",
        "cliente": cliente.to_dict(),
        "cobrancas_geradas": len(cobrancas_criadas)
    })


@clientes_bp.route('/<int:id>/rejeitar', methods=['POST'])
@jwt_required()
def rejeitar_cliente(id):
    """Rejeita cliente"""
    user_id = int(get_jwt_identity())
    cliente = Cliente.query.filter_by(id=id, usuario_id=user_id).first()

    if not cliente:
        return jsonify({"error": "Cliente nao encontrado"}), 404

    data = request.get_json() or {}

    cliente.status = 'rejeitado'
    cliente.ativo = False
    cliente.observacoes = data.get('motivo', cliente.observacoes)

    db.session.commit()

    return jsonify({
        "message": "Cliente rejeitado",
        "cliente": cliente.to_dict()
    })


@clientes_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_cliente(id):
    """Remove cliente"""
    user_id = int(get_jwt_identity())
    cliente = Cliente.query.filter_by(id=id, usuario_id=user_id).first()

    if not cliente:
        return jsonify({"error": "Cliente nao encontrado"}), 404

    # Soft delete
    cliente.ativo = False
    cliente.status = 'cancelado'
    db.session.commit()

    return jsonify({"message": "Cliente removido com sucesso"})


@clientes_bp.route('/resumo', methods=['GET'])
@jwt_required()
def get_resumo():
    """Retorna resumo de clientes"""
    user_id = int(get_jwt_identity())

    clientes = Cliente.query.filter_by(usuario_id=user_id).all()

    em_analise = [c for c in clientes if c.status == 'analise' and not c.is_meta]
    aprovados = [c for c in clientes if c.status == 'aprovado' and c.ativo and not c.is_meta]
    metas = [c for c in clientes if c.is_meta]

    total_implementacao = sum(c.valor_implementacao for c in aprovados)
    total_implementacao_paga = sum(c.valor_pago_implementacao for c in aprovados)
    total_mensalidade = sum(c.valor_mensalidade for c in aprovados)

    return jsonify({
        "total_em_analise": len(em_analise),
        "total_aprovados": len(aprovados),
        "total_metas": len(metas),
        "total_implementacao": total_implementacao,
        "total_implementacao_paga": total_implementacao_paga,
        "total_mensalidade_mensal": total_mensalidade,
        "em_analise": [c.to_dict() for c in em_analise],
        "aprovados": [c.to_dict() for c in aprovados],
        "metas": [c.to_dict() for c in metas]
    })


@clientes_bp.route('/converter-meta/<int:id>', methods=['POST'])
@jwt_required()
def converter_meta(id):
    """Converte uma meta em cliente em analise"""
    user_id = int(get_jwt_identity())
    cliente = Cliente.query.filter_by(id=id, usuario_id=user_id).first()

    if not cliente:
        return jsonify({"error": "Cliente nao encontrado"}), 404

    # Gerar identificador PIX
    pix_identificador = f"CLI{uuid.uuid4().hex[:8].upper()}"

    cliente.is_meta = False
    cliente.ativo = True
    cliente.status = 'analise'
    cliente.pix_identificador = pix_identificador

    db.session.commit()

    return jsonify({
        "message": "Meta convertida para cliente em analise",
        "cliente": cliente.to_dict(),
        "pix_identificador": pix_identificador
    })


# ==================== COBRANCAS ====================

@clientes_bp.route('/<int:id>/cobrancas', methods=['GET'])
@jwt_required()
def get_cobrancas_cliente(id):
    """Lista cobrancas de um cliente"""
    user_id = int(get_jwt_identity())
    cliente = Cliente.query.filter_by(id=id, usuario_id=user_id).first()

    if not cliente:
        return jsonify({"error": "Cliente nao encontrado"}), 404

    status = request.args.get('status')
    query = Cobranca.query.filter_by(cliente_id=id)

    if status:
        query = query.filter_by(status=status)

    cobrancas = query.order_by(Cobranca.data_vencimento.desc()).all()

    return jsonify([c.to_dict() for c in cobrancas])


@clientes_bp.route('/cobrancas', methods=['GET'])
@jwt_required()
def get_todas_cobrancas():
    """Lista todas as cobrancas do usuario"""
    user_id = int(get_jwt_identity())
    status = request.args.get('status')
    mes = request.args.get('mes', type=int)
    ano = request.args.get('ano', type=int)

    query = Cobranca.query.filter_by(usuario_id=user_id)

    if status:
        query = query.filter_by(status=status)
    if mes:
        query = query.filter_by(mes_referencia=mes)
    if ano:
        query = query.filter_by(ano_referencia=ano)

    cobrancas = query.order_by(Cobranca.data_vencimento.desc()).all()

    return jsonify([c.to_dict() for c in cobrancas])


@clientes_bp.route('/cobrancas/<int:id>/pagar', methods=['POST'])
@jwt_required()
def pagar_cobranca(id):
    """Marca cobranca como paga manualmente"""
    user_id = int(get_jwt_identity())
    cobranca = Cobranca.query.filter_by(id=id, usuario_id=user_id).first()

    if not cobranca:
        return jsonify({"error": "Cobranca nao encontrada"}), 404

    data = request.get_json() or {}

    cobranca.status = 'pago'
    cobranca.data_pagamento = datetime.now()
    cobranca.valor_pago = data.get('valor_pago', cobranca.valor)
    cobranca.mercadopago_id = data.get('mercadopago_id')

    db.session.commit()

    return jsonify({
        "message": "Cobranca marcada como paga",
        "cobranca": cobranca.to_dict()
    })


@clientes_bp.route('/cobrancas/gerar', methods=['POST'])
@jwt_required()
def gerar_cobrancas_todos():
    """Gera cobrancas para todos os clientes aprovados"""
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    meses = data.get('meses', 1)

    clientes = Cliente.query.filter_by(
        usuario_id=user_id,
        status='aprovado',
        ativo=True,
        is_meta=False
    ).all()

    total_cobrancas = 0
    for cliente in clientes:
        cobrancas = gerar_cobrancas_cliente(cliente, user_id, meses)
        total_cobrancas += len(cobrancas)

    db.session.commit()

    return jsonify({
        "message": f"Cobrancas geradas para {len(clientes)} clientes",
        "total_cobrancas": total_cobrancas
    })


def gerar_cobrancas_cliente(cliente, user_id, meses=12):
    """Funcao auxiliar para gerar cobrancas de um cliente"""
    cobrancas_criadas = []
    hoje = datetime.now()

    for i in range(meses):
        data_ref = hoje + relativedelta(months=i)
        mes = data_ref.month
        ano = data_ref.year

        # Verificar se ja existe cobranca para este mes
        existente = Cobranca.query.filter_by(
            cliente_id=cliente.id,
            mes_referencia=mes,
            ano_referencia=ano
        ).first()

        if existente:
            continue

        # Calcular data de vencimento
        dia = min(cliente.dia_vencimento, 28)  # Evitar problemas com fevereiro
        data_vencimento = datetime(ano, mes, dia)

        cobranca = Cobranca(
            cliente_id=cliente.id,
            usuario_id=user_id,
            descricao=f"Mensalidade {mes:02d}/{ano} - {cliente.nome}",
            valor=cliente.valor_mensalidade,
            mes_referencia=mes,
            ano_referencia=ano,
            data_vencimento=data_vencimento,
            status='pendente'
        )

        db.session.add(cobranca)
        cobrancas_criadas.append(cobranca)

    return cobrancas_criadas

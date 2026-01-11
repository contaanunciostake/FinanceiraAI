from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from . import receitas_bp
from models import Receita
from database import db

@receitas_bp.route('/', methods=['GET'])
@jwt_required()
def get_receitas():
    """Lista todas as receitas do usuario"""
    user_id = int(get_jwt_identity())
    mes = request.args.get('mes', type=int)
    ano = request.args.get('ano', type=int)

    query = Receita.query.filter_by(usuario_id=user_id, ativo=True)

    receitas = query.order_by(Receita.data_inicio.desc()).all()

    # Filtrar receitas ativas para o mes/ano especificado
    resultado = []
    for r in receitas:
        receita_dict = r.to_dict()

        if mes and ano:
            data_inicio = r.data_inicio
            meses_desde_inicio = (ano - data_inicio.year) * 12 + (mes - data_inicio.month)

            if r.tipo == 'unica':
                if data_inicio.month == mes and data_inicio.year == ano:
                    receita_dict['valor_mes'] = r.valor_bruto
                else:
                    receita_dict['valor_mes'] = 0
            else:  # mensal
                if meses_desde_inicio >= 0 and (not r.meses or meses_desde_inicio < r.meses):
                    receita_dict['valor_mes'] = r.valor_bruto
                else:
                    receita_dict['valor_mes'] = 0
        else:
            receita_dict['valor_mes'] = r.valor_bruto

        resultado.append(receita_dict)

    return jsonify(resultado)

@receitas_bp.route('/', methods=['POST'])
@jwt_required()
def create_receita():
    """Cria nova receita"""
    user_id = int(get_jwt_identity())
    data = request.get_json()

    required = ['descricao', 'valor_bruto']
    for field in required:
        if field not in data:
            return jsonify({"error": f"Campo {field} e obrigatorio"}), 400

    receita = Receita(
        descricao=data['descricao'],
        valor_bruto=data['valor_bruto'],
        imposto=data.get('imposto', 0.05),
        tipo=data.get('tipo', 'mensal'),
        data_inicio=datetime.fromisoformat(data['data_inicio']) if data.get('data_inicio') else datetime.now(),
        meses=data.get('meses'),
        usuario_id=user_id
    )

    db.session.add(receita)
    db.session.commit()

    return jsonify(receita.to_dict()), 201

@receitas_bp.route('/<int:id>', methods=['PUT'])
@jwt_required()
def update_receita(id):
    """Atualiza receita"""
    user_id = int(get_jwt_identity())
    receita = Receita.query.filter_by(id=id, usuario_id=user_id).first()

    if not receita:
        return jsonify({"error": "Receita nao encontrada"}), 404

    data = request.get_json()

    for field in ['descricao', 'valor_bruto', 'imposto', 'tipo', 'meses', 'ativo']:
        if field in data:
            setattr(receita, field, data[field])

    if 'data_inicio' in data:
        receita.data_inicio = datetime.fromisoformat(data['data_inicio'])

    db.session.commit()

    return jsonify(receita.to_dict())

@receitas_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_receita(id):
    """Remove receita (soft delete)"""
    user_id = int(get_jwt_identity())
    receita = Receita.query.filter_by(id=id, usuario_id=user_id).first()

    if not receita:
        return jsonify({"error": "Receita nao encontrada"}), 404

    receita.ativo = False
    db.session.commit()

    return jsonify({"message": "Receita removida com sucesso"})

@receitas_bp.route('/resumo', methods=['GET'])
@jwt_required()
def get_resumo():
    """Retorna resumo de receitas"""
    user_id = int(get_jwt_identity())
    ano = request.args.get('ano', datetime.now().year, type=int)

    receitas = Receita.query.filter_by(usuario_id=user_id, ativo=True).all()

    total_bruto_ano = 0
    total_impostos_ano = 0
    por_mes = {}

    for mes in range(1, 13):
        mes_bruto = 0
        mes_impostos = 0

        for r in receitas:
            data_inicio = r.data_inicio
            meses_desde_inicio = (ano - data_inicio.year) * 12 + (mes - data_inicio.month)

            if r.tipo == 'unica':
                if data_inicio.month == mes and data_inicio.year == ano:
                    mes_bruto += r.valor_bruto
                    mes_impostos += r.valor_bruto * r.imposto
            else:
                if meses_desde_inicio >= 0 and (not r.meses or meses_desde_inicio < r.meses):
                    mes_bruto += r.valor_bruto
                    mes_impostos += r.valor_bruto * r.imposto

        total_bruto_ano += mes_bruto
        total_impostos_ano += mes_impostos

        por_mes[mes] = {
            "bruto": mes_bruto,
            "impostos": mes_impostos,
            "liquido": mes_bruto - mes_impostos
        }

    liquido_ano = total_bruto_ano - total_impostos_ano

    return jsonify({
        "ano": ano,
        "bruto": total_bruto_ano,
        "impostos": total_impostos_ano,
        "liquido": liquido_ano,
        "empresa_reserva": liquido_ano * 0.20,
        "socio_1": liquido_ano * 0.40,
        "socio_2": liquido_ano * 0.40,
        "por_mes": por_mes
    })

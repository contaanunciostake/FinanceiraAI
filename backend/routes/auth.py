from flask import request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from . import auth_bp
from models import Usuario
from database import db
import bcrypt

@auth_bp.route('/register', methods=['POST'])
def register():
    """Registra novo usuario (socio por padrao)"""
    data = request.get_json()

    if not data.get('nome') or not data.get('email') or not data.get('senha'):
        return jsonify({"error": "Nome, email e senha sao obrigatorios"}), 400

    existente = Usuario.query.filter_by(email=data['email']).first()
    if existente:
        return jsonify({"error": "Email ja cadastrado"}), 400

    senha_hash = bcrypt.hashpw(data['senha'].encode('utf-8'), bcrypt.gensalt())

    # Role padrao e socio, mas pode ser especificado
    role = data.get('role', 'socio')
    if role not in ['socio', 'contador', 'admin']:
        role = 'socio'

    usuario = Usuario(
        nome=data['nome'],
        email=data['email'],
        senha_hash=senha_hash.decode('utf-8'),
        role=role,
        cpf=data.get('cpf'),
        telefone=data.get('telefone')
    )

    db.session.add(usuario)
    db.session.commit()

    access_token = create_access_token(identity=str(usuario.id))

    return jsonify({
        "message": "Usuario criado com sucesso",
        "user": usuario.to_dict(),
        "access_token": access_token
    }), 201


@auth_bp.route('/register/contador', methods=['POST'])
def register_contador():
    """Registra novo contador (requer codigo de acesso)"""
    data = request.get_json()

    # Codigo de acesso para contadores (pode ser configurado no .env)
    codigo_acesso = data.get('codigo_acesso')
    if codigo_acesso != 'CONTADOR2024':  # TODO: mover para .env
        return jsonify({"error": "Codigo de acesso invalido"}), 403

    if not data.get('nome') or not data.get('email') or not data.get('senha'):
        return jsonify({"error": "Nome, email e senha sao obrigatorios"}), 400

    existente = Usuario.query.filter_by(email=data['email']).first()
    if existente:
        return jsonify({"error": "Email ja cadastrado"}), 400

    senha_hash = bcrypt.hashpw(data['senha'].encode('utf-8'), bcrypt.gensalt())

    usuario = Usuario(
        nome=data['nome'],
        email=data['email'],
        senha_hash=senha_hash.decode('utf-8'),
        role='contador',
        cpf=data.get('cpf'),
        telefone=data.get('telefone')
    )

    db.session.add(usuario)
    db.session.commit()

    access_token = create_access_token(identity=str(usuario.id))

    return jsonify({
        "message": "Contador criado com sucesso",
        "user": usuario.to_dict(),
        "access_token": access_token
    }), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    """Autentica usuario"""
    data = request.get_json()

    if not data.get('email') or not data.get('senha'):
        return jsonify({"error": "Email e senha sao obrigatorios"}), 400

    usuario = Usuario.query.filter_by(email=data['email']).first()

    if not usuario:
        return jsonify({"error": "Credenciais invalidas"}), 401

    if not bcrypt.checkpw(data['senha'].encode('utf-8'), usuario.senha_hash.encode('utf-8')):
        return jsonify({"error": "Credenciais invalidas"}), 401

    access_token = create_access_token(identity=str(usuario.id))

    return jsonify({
        "message": "Login realizado com sucesso",
        "user": usuario.to_dict(),
        "access_token": access_token
    })

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_me():
    """Retorna dados do usuario logado"""
    user_id = int(get_jwt_identity())
    usuario = Usuario.query.get(user_id)

    if not usuario:
        return jsonify({"error": "Usuario nao encontrado"}), 404

    return jsonify(usuario.to_dict())

@auth_bp.route('/update-mp-token', methods=['PUT'])
@jwt_required()
def update_mp_token():
    """Atualiza token do Mercado Pago"""
    user_id = get_jwt_identity()
    data = request.get_json()

    usuario = Usuario.query.get(user_id)
    if not usuario:
        return jsonify({"error": "Usuario nao encontrado"}), 404

    usuario.mercadopago_token = data.get('token')
    db.session.commit()

    return jsonify({"message": "Token atualizado com sucesso"})

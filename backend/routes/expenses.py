from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from . import expenses_bp
from models import Despesa
from database import db
from services import ExpenseClassifier

# Initialize classifier
expense_classifier = ExpenseClassifier()


@expenses_bp.route('/', methods=['GET'])
@jwt_required()
def get_expenses():
    """Lista todas as despesas do usuario"""
    user_id = int(get_jwt_identity())
    mes = request.args.get('mes', type=int)
    ano = request.args.get('ano', type=int)
    categoria = request.args.get('categoria')

    query = Despesa.query.filter_by(usuario_id=user_id, ativo=True)

    if mes and ano:
        query = query.filter(
            db.extract('month', Despesa.data) == mes,
            db.extract('year', Despesa.data) == ano
        )

    if categoria:
        query = query.filter_by(categoria=categoria)

    despesas = query.order_by(Despesa.data.desc()).all()

    return jsonify([d.to_dict() for d in despesas])


@expenses_bp.route('/', methods=['POST'])
@jwt_required()
def create_expense():
    """
    Cria nova despesa com classificacao automatica por IA.

    Se a categoria nao for fornecida, o sistema classifica automaticamente.
    """
    user_id = int(get_jwt_identity())
    data = request.get_json()

    required = ['descricao', 'valor']
    for field in required:
        if field not in data:
            return jsonify({"error": f"Campo {field} e obrigatorio"}), 400

    # Check if auto-classification is needed
    auto_classify = not data.get('categoria') or data.get('auto_classificar', False)
    classification_result = None

    if auto_classify:
        # Get user's expense history for pattern detection
        historico = Despesa.query.filter_by(
            usuario_id=user_id,
            ativo=True
        ).order_by(Despesa.data.desc()).limit(50).all()

        historico_dicts = [d.to_dict() for d in historico]

        # Classify the expense
        classification_result = expense_classifier.classify(
            descricao=data['descricao'],
            valor=float(data['valor']),
            data=datetime.fromisoformat(data['data']) if data.get('data') else datetime.now(),
            origem=data.get('origem', 'manual'),
            historico_usuario=historico_dicts
        )

        # Use AI classification
        categoria = classification_result.categoria
        tipo = classification_result.tipo_sugerido
    else:
        categoria = data['categoria']
        tipo = data.get('tipo', 'variavel')

    despesa = Despesa(
        categoria=categoria,
        descricao=data['descricao'],
        valor=data['valor'],
        tipo=tipo,
        data=datetime.fromisoformat(data['data']) if data.get('data') else datetime.now(),
        origem=data.get('origem', 'manual'),
        usuario_id=user_id
    )

    db.session.add(despesa)
    db.session.commit()

    response = despesa.to_dict()

    # Include classification details if auto-classified
    if classification_result:
        response['classificacao_ia'] = classification_result.to_dict()

    return jsonify(response), 201


@expenses_bp.route('/<int:id>', methods=['PUT'])
@jwt_required()
def update_expense(id):
    """Atualiza despesa"""
    user_id = int(get_jwt_identity())
    despesa = Despesa.query.filter_by(id=id, usuario_id=user_id).first()

    if not despesa:
        return jsonify({"error": "Despesa nao encontrada"}), 404

    data = request.get_json()

    for field in ['categoria', 'descricao', 'valor', 'tipo', 'ativo']:
        if field in data:
            setattr(despesa, field, data[field])

    if 'data' in data:
        despesa.data = datetime.fromisoformat(data['data'])

    db.session.commit()

    return jsonify(despesa.to_dict())


@expenses_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_expense(id):
    """Remove despesa (soft delete)"""
    user_id = int(get_jwt_identity())
    despesa = Despesa.query.filter_by(id=id, usuario_id=user_id).first()

    if not despesa:
        return jsonify({"error": "Despesa nao encontrada"}), 404

    despesa.ativo = False
    db.session.commit()

    return jsonify({"message": "Despesa removida com sucesso"})


@expenses_bp.route('/resumo', methods=['GET'])
@jwt_required()
def get_resumo():
    """Retorna resumo de despesas por categoria"""
    user_id = int(get_jwt_identity())
    mes = request.args.get('mes', datetime.now().month, type=int)
    ano = request.args.get('ano', datetime.now().year, type=int)

    despesas = Despesa.query.filter(
        Despesa.usuario_id == user_id,
        Despesa.ativo == True,
        db.extract('month', Despesa.data) == mes,
        db.extract('year', Despesa.data) == ano
    ).all()

    por_categoria = {}
    por_tipo = {'fixa': 0, 'variavel': 0, 'investimento': 0}
    total = 0

    for d in despesas:
        total += d.valor
        por_tipo[d.tipo] = por_tipo.get(d.tipo, 0) + d.valor

        if d.categoria not in por_categoria:
            por_categoria[d.categoria] = {'total': 0, 'quantidade': 0}

        por_categoria[d.categoria]['total'] += d.valor
        por_categoria[d.categoria]['quantidade'] += 1

    return jsonify({
        "mes": mes,
        "ano": ano,
        "total": total,
        "por_categoria": por_categoria,
        "por_tipo": por_tipo,
        "quantidade_despesas": len(despesas)
    })


@expenses_bp.route('/categorias', methods=['GET'])
def get_categorias():
    """Lista categorias disponiveis com subcategorias"""
    include_subcategorias = request.args.get('subcategorias', 'false').lower() == 'true'

    if include_subcategorias:
        return jsonify({
            "categorias": expense_classifier.get_categories(),
            "subcategorias": {
                cat: expense_classifier.get_subcategories(cat)
                for cat in expense_classifier.get_categories()
            }
        })

    return jsonify(expense_classifier.get_categories())


# ==================== AI CLASSIFICATION ENDPOINTS ====================

@expenses_bp.route('/classify', methods=['POST'])
@jwt_required()
def classify_expense():
    """
    Classifica uma despesa usando IA sem criar no banco.
    Util para preview antes de salvar.

    Request body:
    {
        "descricao": "Descricao da despesa",
        "valor": 100.00,
        "data": "2024-01-15T10:30:00" (opcional)
    }

    Response:
    {
        "categoria": "alimentacao",
        "subcategoria": "restaurante",
        "confianca": 0.95,
        "recorrente": false,
        "frequencia_sugerida": null,
        "tipo_sugerido": "variavel",
        "tags": ["almoco", "ifood"],
        "justificativa": "Identificado como pedido de delivery de comida"
    }
    """
    user_id = int(get_jwt_identity())
    data = request.get_json()

    if not data.get('descricao'):
        return jsonify({"error": "Campo descricao e obrigatorio"}), 400

    if not data.get('valor'):
        return jsonify({"error": "Campo valor e obrigatorio"}), 400

    # Get user's expense history for better classification
    historico = Despesa.query.filter_by(
        usuario_id=user_id,
        ativo=True
    ).order_by(Despesa.data.desc()).limit(50).all()

    historico_dicts = [d.to_dict() for d in historico]

    # Classify
    result = expense_classifier.classify(
        descricao=data['descricao'],
        valor=float(data['valor']),
        data=datetime.fromisoformat(data['data']) if data.get('data') else None,
        origem=data.get('origem'),
        historico_usuario=historico_dicts
    )

    return jsonify(result.to_dict())


@expenses_bp.route('/classify/batch', methods=['POST'])
@jwt_required()
def classify_expenses_batch():
    """
    Classifica multiplas despesas em lote.

    Request body:
    {
        "despesas": [
            {"descricao": "iFood", "valor": 45.90},
            {"descricao": "Uber", "valor": 28.00},
            ...
        ]
    }

    Response:
    {
        "classificacoes": [
            {"categoria": "alimentacao", ...},
            {"categoria": "transporte", ...},
            ...
        ]
    }
    """
    user_id = int(get_jwt_identity())
    data = request.get_json()

    if not data.get('despesas') or not isinstance(data['despesas'], list):
        return jsonify({"error": "Campo despesas deve ser uma lista"}), 400

    if len(data['despesas']) > 50:
        return jsonify({"error": "Maximo de 50 despesas por requisicao"}), 400

    # Get user's expense history
    historico = Despesa.query.filter_by(
        usuario_id=user_id,
        ativo=True
    ).order_by(Despesa.data.desc()).limit(50).all()

    historico_dicts = [d.to_dict() for d in historico]

    # Classify batch
    results = expense_classifier.classify_batch(
        despesas=data['despesas'],
        historico_usuario=historico_dicts
    )

    return jsonify({
        "classificacoes": [r.to_dict() for r in results]
    })


@expenses_bp.route('/reclassify/<int:id>', methods=['POST'])
@jwt_required()
def reclassify_expense(id):
    """
    Reclassifica uma despesa existente usando IA.
    Atualiza a categoria e tipo no banco de dados.

    Request body (opcional):
    {
        "aplicar": true  # Se deve aplicar a nova classificacao no banco
    }

    Response:
    {
        "despesa_original": {...},
        "nova_classificacao": {...},
        "aplicado": true/false
    }
    """
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}

    despesa = Despesa.query.filter_by(id=id, usuario_id=user_id).first()

    if not despesa:
        return jsonify({"error": "Despesa nao encontrada"}), 404

    # Get user's expense history
    historico = Despesa.query.filter_by(
        usuario_id=user_id,
        ativo=True
    ).filter(Despesa.id != id).order_by(Despesa.data.desc()).limit(50).all()

    historico_dicts = [d.to_dict() for d in historico]

    # Reclassify
    result = expense_classifier.classify(
        descricao=despesa.descricao,
        valor=despesa.valor,
        data=despesa.data,
        origem=despesa.origem,
        historico_usuario=historico_dicts
    )

    despesa_original = despesa.to_dict()
    aplicado = False

    # Apply new classification if requested
    if data.get('aplicar', False):
        despesa.categoria = result.categoria
        despesa.tipo = result.tipo_sugerido
        db.session.commit()
        aplicado = True

    return jsonify({
        "despesa_original": despesa_original,
        "nova_classificacao": result.to_dict(),
        "aplicado": aplicado,
        "despesa_atualizada": despesa.to_dict() if aplicado else None
    })


@expenses_bp.route('/reclassify/all', methods=['POST'])
@jwt_required()
def reclassify_all_expenses():
    """
    Reclassifica todas as despesas do usuario usando IA.
    Util para migrar despesas antigas para o novo sistema de classificacao.

    Request body:
    {
        "aplicar": true,  # Se deve aplicar as novas classificacoes
        "apenas_outros": true,  # Reclassificar apenas despesas na categoria 'outros'
        "mes": 1,  # Filtrar por mes (opcional)
        "ano": 2024  # Filtrar por ano (opcional)
    }

    Response:
    {
        "total_processadas": 50,
        "reclassificadas": 45,
        "sem_alteracao": 5,
        "detalhes": [...]
    }
    """
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}

    query = Despesa.query.filter_by(usuario_id=user_id, ativo=True)

    # Apply filters
    if data.get('apenas_outros'):
        query = query.filter(Despesa.categoria.in_(['outros', 'Outros']))

    if data.get('mes') and data.get('ano'):
        query = query.filter(
            db.extract('month', Despesa.data) == data['mes'],
            db.extract('year', Despesa.data) == data['ano']
        )

    despesas = query.order_by(Despesa.data.desc()).limit(200).all()  # Limit to 200

    if not despesas:
        return jsonify({
            "total_processadas": 0,
            "reclassificadas": 0,
            "sem_alteracao": 0,
            "detalhes": []
        })

    # Prepare batch classification
    despesas_para_classificar = [
        {
            "descricao": d.descricao,
            "valor": d.valor,
            "data": d.data,
            "origem": d.origem
        }
        for d in despesas
    ]

    # Classify all
    resultados = expense_classifier.classify_batch(despesas_para_classificar)

    detalhes = []
    reclassificadas = 0
    sem_alteracao = 0

    for i, (despesa, resultado) in enumerate(zip(despesas, resultados)):
        categoria_antiga = despesa.categoria
        categoria_nova = resultado.categoria
        tipo_antigo = despesa.tipo
        tipo_novo = resultado.tipo_sugerido

        alterou = (categoria_antiga.lower() != categoria_nova.lower()) or (tipo_antigo != tipo_novo)

        if alterou and data.get('aplicar', False):
            despesa.categoria = categoria_nova
            despesa.tipo = tipo_novo
            reclassificadas += 1
        elif alterou:
            reclassificadas += 1
        else:
            sem_alteracao += 1

        detalhes.append({
            "id": despesa.id,
            "descricao": despesa.descricao,
            "categoria_antiga": categoria_antiga,
            "categoria_nova": categoria_nova,
            "tipo_antigo": tipo_antigo,
            "tipo_novo": tipo_novo,
            "alterou": alterou,
            "confianca": resultado.confianca
        })

    if data.get('aplicar', False):
        db.session.commit()

    return jsonify({
        "total_processadas": len(despesas),
        "reclassificadas": reclassificadas,
        "sem_alteracao": sem_alteracao,
        "aplicado": data.get('aplicar', False),
        "detalhes": detalhes
    })


@expenses_bp.route('/classifier/cache/clear', methods=['POST'])
@jwt_required()
def clear_classifier_cache():
    """Limpa o cache do classificador de despesas"""
    cleared = expense_classifier.clear_cache()
    return jsonify({
        "message": "Cache limpo com sucesso",
        "entradas_removidas": cleared
    })

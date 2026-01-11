"""
Routes for Knowledge Base (RAG) operations.
Provides endpoints for searching, adding, and managing financial knowledge.
"""

from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime

from . import knowledge_bp
from models import Usuario, KnowledgeDocument, db
from services.financial_rag import get_knowledge_base, FinancialKnowledgeBase


@knowledge_bp.route('/search', methods=['GET'])
@jwt_required()
def search_knowledge():
    """
    Search the financial knowledge base.

    Query Parameters:
        q (str): Search query (required)
        top_k (int): Number of results to return (default: 5)
        categoria (str): Filter by category (optional)

    Returns:
        JSON with search results and context
    """
    query = request.args.get('q', '').strip()

    if not query:
        return jsonify({
            "success": False,
            "error": "Parametro 'q' (query) e obrigatorio"
        }), 400

    top_k = request.args.get('top_k', 5, type=int)
    categoria = request.args.get('categoria', None)

    # Validate top_k
    if top_k < 1:
        top_k = 1
    elif top_k > 20:
        top_k = 20

    # Validate category if provided
    kb = get_knowledge_base()
    if categoria and categoria not in kb.CATEGORIAS:
        return jsonify({
            "success": False,
            "error": f"Categoria invalida. Use uma das: {', '.join(kb.CATEGORIAS)}"
        }), 400

    try:
        # Search in ChromaDB
        resultados = kb.buscar_contexto(query, top_k=top_k, categoria=categoria)

        # Update consultation count in database for matched documents
        for resultado in resultados:
            # Try to find matching document in database by embedding_id
            doc = KnowledgeDocument.query.filter_by(
                embedding_id=resultado.get('metadata', {}).get('id')
            ).first()
            if doc:
                doc.vezes_consultado += 1
                doc.ultima_consulta = datetime.utcnow()

        db.session.commit()

        return jsonify({
            "success": True,
            "query": query,
            "categoria_filtro": categoria,
            "total_resultados": len(resultados),
            "resultados": resultados
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": f"Erro ao buscar conhecimento: {str(e)}"
        }), 500


@knowledge_bp.route('/add', methods=['POST'])
@jwt_required()
def add_knowledge():
    """
    Add new knowledge to the knowledge base.
    Only admins can add new knowledge.

    Request Body:
        content (str): Knowledge content (required)
        categoria (str): Category (required)
        fonte (str): Source of the information (optional)

    Returns:
        JSON with operation result
    """
    user_id = get_jwt_identity()
    usuario = Usuario.query.get(user_id)

    if not usuario or not usuario.is_admin():
        return jsonify({
            "success": False,
            "error": "Acesso negado. Apenas administradores podem adicionar conhecimento."
        }), 403

    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "error": "Dados nao fornecidos"
        }), 400

    content = data.get('content', '').strip()
    categoria = data.get('categoria', '').strip()
    fonte = data.get('fonte', 'admin').strip()

    if not content:
        return jsonify({
            "success": False,
            "error": "Campo 'content' e obrigatorio"
        }), 400

    if not categoria:
        return jsonify({
            "success": False,
            "error": "Campo 'categoria' e obrigatorio"
        }), 400

    kb = get_knowledge_base()

    if categoria not in kb.CATEGORIAS:
        return jsonify({
            "success": False,
            "error": f"Categoria invalida. Use uma das: {', '.join(kb.CATEGORIAS)}"
        }), 400

    try:
        # Add to ChromaDB
        resultado = kb.adicionar_conhecimento(
            texto=content,
            categoria=categoria,
            fonte=fonte
        )

        if not resultado["success"]:
            return jsonify(resultado), 400

        # Also save to database for tracking
        doc = KnowledgeDocument(
            content=content,
            categoria=categoria,
            fonte=fonte,
            embedding_id=resultado.get("id")
        )
        db.session.add(doc)
        db.session.commit()

        # Persist ChromaDB
        kb.persist()

        return jsonify({
            "success": True,
            "message": "Conhecimento adicionado com sucesso",
            "id": resultado.get("id"),
            "database_id": doc.id,
            "categoria": categoria
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": f"Erro ao adicionar conhecimento: {str(e)}"
        }), 500


@knowledge_bp.route('/categories', methods=['GET'])
@jwt_required()
def list_categories():
    """
    List all available knowledge categories with document counts.

    Returns:
        JSON with list of categories
    """
    try:
        kb = get_knowledge_base()
        categorias = kb.listar_categorias()

        return jsonify({
            "success": True,
            "total_categorias": len(categorias),
            "categorias": categorias
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Erro ao listar categorias: {str(e)}"
        }), 500


@knowledge_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_statistics():
    """
    Get statistics about the knowledge base.

    Returns:
        JSON with knowledge base statistics
    """
    user_id = get_jwt_identity()
    usuario = Usuario.query.get(user_id)

    if not usuario or not usuario.is_admin():
        return jsonify({
            "success": False,
            "error": "Acesso negado. Apenas administradores podem ver estatisticas."
        }), 403

    try:
        kb = get_knowledge_base()
        stats = kb.obter_estatisticas()

        # Add database statistics
        db_stats = {
            "documentos_rastreados": KnowledgeDocument.query.count(),
            "documentos_ativos": KnowledgeDocument.query.filter_by(is_active=True).count(),
            "total_consultas": db.session.query(
                db.func.sum(KnowledgeDocument.vezes_consultado)
            ).scalar() or 0
        }

        # Get most consulted documents
        top_consultados = KnowledgeDocument.query.order_by(
            KnowledgeDocument.vezes_consultado.desc()
        ).limit(5).all()

        return jsonify({
            "success": True,
            "chromadb": stats,
            "database": db_stats,
            "top_consultados": [doc.to_summary() for doc in top_consultados]
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Erro ao obter estatisticas: {str(e)}"
        }), 500


@knowledge_bp.route('/enrich', methods=['POST'])
@jwt_required()
def enrich_prompt():
    """
    Enrich a query with relevant context from the knowledge base.
    Useful for preparing prompts for AI.

    Request Body:
        query (str): User's question or query (required)
        user_context (dict): Additional user context (optional)
        top_k (int): Number of context documents to include (default: 5)

    Returns:
        JSON with enriched prompt
    """
    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "error": "Dados nao fornecidos"
        }), 400

    query = data.get('query', '').strip()
    if not query:
        return jsonify({
            "success": False,
            "error": "Campo 'query' e obrigatorio"
        }), 400

    user_context = data.get('user_context', None)
    top_k = data.get('top_k', 5)

    try:
        kb = get_knowledge_base()
        enriched = kb.enriquecer_prompt(
            query=query,
            user_context=user_context,
            top_k=top_k
        )

        # Get the raw context for reference
        contextos = kb.buscar_contexto(query, top_k=top_k)

        return jsonify({
            "success": True,
            "prompt_enriquecido": enriched,
            "contextos_usados": len(contextos),
            "contextos": contextos
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Erro ao enriquecer prompt: {str(e)}"
        }), 500


@knowledge_bp.route('/document/<embedding_id>', methods=['DELETE'])
@jwt_required()
def delete_knowledge(embedding_id):
    """
    Delete a knowledge document.
    Only admins can delete knowledge.

    Path Parameters:
        embedding_id (str): The embedding ID of the document to delete

    Returns:
        JSON with operation result
    """
    user_id = get_jwt_identity()
    usuario = Usuario.query.get(user_id)

    if not usuario or not usuario.is_admin():
        return jsonify({
            "success": False,
            "error": "Acesso negado. Apenas administradores podem remover conhecimento."
        }), 403

    try:
        kb = get_knowledge_base()
        resultado = kb.remover_conhecimento(embedding_id)

        if not resultado["success"]:
            return jsonify(resultado), 404

        # Also remove from database
        doc = KnowledgeDocument.query.filter_by(embedding_id=embedding_id).first()
        if doc:
            db.session.delete(doc)
            db.session.commit()

        # Persist ChromaDB
        kb.persist()

        return jsonify({
            "success": True,
            "message": "Conhecimento removido com sucesso"
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": f"Erro ao remover conhecimento: {str(e)}"
        }), 500


@knowledge_bp.route('/document/<embedding_id>', methods=['PUT'])
@jwt_required()
def update_knowledge(embedding_id):
    """
    Update a knowledge document.
    Only admins can update knowledge.

    Path Parameters:
        embedding_id (str): The embedding ID of the document to update

    Request Body:
        content (str): New content (optional)
        categoria (str): New category (optional)
        fonte (str): New source (optional)

    Returns:
        JSON with operation result
    """
    user_id = get_jwt_identity()
    usuario = Usuario.query.get(user_id)

    if not usuario or not usuario.is_admin():
        return jsonify({
            "success": False,
            "error": "Acesso negado. Apenas administradores podem atualizar conhecimento."
        }), 403

    data = request.get_json()
    if not data:
        return jsonify({
            "success": False,
            "error": "Dados nao fornecidos"
        }), 400

    content = data.get('content', '').strip() or None
    categoria = data.get('categoria', '').strip() or None
    fonte = data.get('fonte', '').strip() or None

    kb = get_knowledge_base()

    if categoria and categoria not in kb.CATEGORIAS:
        return jsonify({
            "success": False,
            "error": f"Categoria invalida. Use uma das: {', '.join(kb.CATEGORIAS)}"
        }), 400

    try:
        resultado = kb.atualizar_conhecimento(
            doc_id=embedding_id,
            texto=content,
            categoria=categoria,
            fonte=fonte
        )

        if not resultado["success"]:
            return jsonify(resultado), 404

        # Update in database
        doc = KnowledgeDocument.query.filter_by(embedding_id=embedding_id).first()
        if doc:
            if content:
                doc.content = content
            if categoria:
                doc.categoria = categoria
            if fonte:
                doc.fonte = fonte
            doc.updated_at = datetime.utcnow()
            db.session.commit()

        # Persist ChromaDB
        kb.persist()

        return jsonify({
            "success": True,
            "message": "Conhecimento atualizado com sucesso"
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": f"Erro ao atualizar conhecimento: {str(e)}"
        }), 500


@knowledge_bp.route('/documents', methods=['GET'])
@jwt_required()
def list_documents():
    """
    List all knowledge documents from the database.
    Only admins can see all documents.

    Query Parameters:
        page (int): Page number (default: 1)
        per_page (int): Items per page (default: 20)
        categoria (str): Filter by category (optional)

    Returns:
        JSON with paginated list of documents
    """
    user_id = get_jwt_identity()
    usuario = Usuario.query.get(user_id)

    if not usuario or not usuario.is_admin():
        return jsonify({
            "success": False,
            "error": "Acesso negado. Apenas administradores podem listar documentos."
        }), 403

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    categoria = request.args.get('categoria', None)

    # Limit per_page
    if per_page > 100:
        per_page = 100

    query = KnowledgeDocument.query

    if categoria:
        query = query.filter_by(categoria=categoria)

    query = query.order_by(KnowledgeDocument.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "success": True,
        "documents": [doc.to_summary() for doc in pagination.items],
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": page,
        "per_page": per_page,
        "has_next": pagination.has_next,
        "has_prev": pagination.has_prev
    })

"""
Chat Routes - Financial Advisor Chatbot API
Provides endpoints for conversational financial advice
"""

from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from . import chat_bp
from services.financial_advisor_chat import FinancialAdvisorChat

# Initialize the financial advisor service
advisor = FinancialAdvisorChat()


@chat_bp.route('/message', methods=['POST'])
@jwt_required()
def send_message():
    """
    Send a message to the financial advisor and get a response.

    Request body:
    {
        "message": "Posso comprar um carro de R$80k?",
        "conversation_id": 123  // optional - if not provided, creates new conversation
    }

    Response:
    {
        "success": true,
        "response": "Based on your financial data...",
        "conversation_id": 123,
        "message_id": 456,
        "tokens_used": 1500
    }
    """
    user_id = int(get_jwt_identity())
    data = request.get_json()

    if not data or not data.get('message'):
        return jsonify({
            "error": "Mensagem e obrigatoria",
            "success": False
        }), 400

    message = data.get('message', '').strip()
    if len(message) < 2:
        return jsonify({
            "error": "Mensagem muito curta",
            "success": False
        }), 400

    if len(message) > 5000:
        return jsonify({
            "error": "Mensagem muito longa (maximo 5000 caracteres)",
            "success": False
        }), 400

    conversation_id = data.get('conversation_id')

    result = advisor.send_message(
        user_id=user_id,
        message=message,
        conversation_id=conversation_id
    )

    if not result.get('success'):
        return jsonify(result), 400

    return jsonify(result), 200


@chat_bp.route('/conversations', methods=['GET'])
@jwt_required()
def list_conversations():
    """
    List user's chat conversations.

    Query params:
    - limit: Maximum number of conversations to return (default 20)

    Response:
    {
        "conversations": [
            {
                "id": 1,
                "title": "Posso comprar um carro?",
                "created_at": "2024-01-15T10:30:00",
                "updated_at": "2024-01-15T10:35:00",
                "message_count": 4
            }
        ]
    }
    """
    user_id = int(get_jwt_identity())
    limit = request.args.get('limit', 20, type=int)

    # Limit the max to prevent abuse
    limit = min(limit, 100)

    conversations = advisor.list_conversations(user_id=user_id, limit=limit)

    return jsonify({
        "success": True,
        "conversations": conversations
    }), 200


@chat_bp.route('/conversations/<int:conversation_id>', methods=['GET'])
@jwt_required()
def get_conversation(conversation_id):
    """
    Get a specific conversation with all its messages.

    Response:
    {
        "id": 1,
        "title": "Posso comprar um carro?",
        "created_at": "2024-01-15T10:30:00",
        "messages": [
            {
                "id": 1,
                "role": "user",
                "content": "Posso comprar um carro de R$80k?",
                "created_at": "2024-01-15T10:30:00"
            },
            {
                "id": 2,
                "role": "assistant",
                "content": "Based on your financial data...",
                "created_at": "2024-01-15T10:30:05"
            }
        ]
    }
    """
    user_id = int(get_jwt_identity())

    conversation = advisor.get_conversation(
        conversation_id=conversation_id,
        user_id=user_id
    )

    if not conversation:
        return jsonify({
            "error": "Conversa nao encontrada",
            "success": False
        }), 404

    return jsonify({
        "success": True,
        "conversation": conversation
    }), 200


@chat_bp.route('/conversations', methods=['POST'])
@jwt_required()
def create_conversation():
    """
    Start a new conversation.

    Request body (optional):
    {
        "title": "Planejamento de aposentadoria"
    }

    Response:
    {
        "success": true,
        "conversation": {
            "id": 1,
            "title": "Planejamento de aposentadoria",
            "created_at": "2024-01-15T10:30:00"
        }
    }
    """
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}

    title = data.get('title')

    conversation = advisor.create_conversation(user_id=user_id, title=title)

    return jsonify({
        "success": True,
        "conversation": conversation
    }), 201


@chat_bp.route('/conversations/<int:conversation_id>', methods=['DELETE'])
@jwt_required()
def delete_conversation(conversation_id):
    """
    Delete a conversation and all its messages.

    Response:
    {
        "success": true,
        "message": "Conversa excluida com sucesso"
    }
    """
    user_id = int(get_jwt_identity())

    deleted = advisor.delete_conversation(
        conversation_id=conversation_id,
        user_id=user_id
    )

    if not deleted:
        return jsonify({
            "error": "Conversa nao encontrada",
            "success": False
        }), 404

    return jsonify({
        "success": True,
        "message": "Conversa excluida com sucesso"
    }), 200


@chat_bp.route('/suggestions', methods=['GET'])
@jwt_required()
def get_suggestions():
    """
    Get suggested questions based on user's financial data.

    Response:
    {
        "success": true,
        "suggestions": [
            "Como esta minha saude financeira?",
            "Posso comprar um carro de R$50k?",
            "Quanto preciso investir para aposentar aos 55?"
        ]
    }
    """
    # These are common useful questions for financial advice
    suggestions = [
        "Como esta minha saude financeira?",
        "Quanto devo guardar por mes para minha reserva de emergencia?",
        "Posso comprar um carro financiado agora?",
        "Quanto preciso investir para aposentar aos 55 anos?",
        "Como posso reduzir minhas despesas mensais?",
        "Qual e a melhor estrategia de investimento para meu perfil?",
        "Estou no caminho certo para bater minha meta?",
        "Devo priorizar pagar dividas ou investir?"
    ]

    return jsonify({
        "success": True,
        "suggestions": suggestions
    }), 200

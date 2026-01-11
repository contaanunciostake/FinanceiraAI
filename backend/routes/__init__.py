from flask import Blueprint

# Blueprints
investments_bp = Blueprint('investments', __name__)
expenses_bp = Blueprint('expenses', __name__)
mercadopago_bp = Blueprint('mercadopago', __name__)
claude_ai_bp = Blueprint('claude_ai', __name__)
auth_bp = Blueprint('auth', __name__)
receitas_bp = Blueprint('receitas', __name__)
clientes_bp = Blueprint('clientes', __name__)
contador_bp = Blueprint('contador', __name__)
audio_bp = Blueprint('audio', __name__)
chat_bp = Blueprint('chat', __name__)
anomalies_bp = Blueprint('anomalies', __name__)
cashflow_bp = Blueprint('cashflow', __name__)
knowledge_bp = Blueprint('knowledge', __name__)
market_alerts_bp = Blueprint('market_alerts', __name__)
health_score_bp = Blueprint('health_score', __name__)
feedback_bp = Blueprint('feedback', __name__)

# Import scenarios blueprint from its module (has its own Blueprint definition)
from .scenarios import scenarios_bp

from . import investments, expenses, mercadopago, claude_ai, auth, receitas, clientes, contador, audio, chat, anomalies, cashflow, knowledge, market_alerts, health_score, feedback

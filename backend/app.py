from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from dotenv import load_dotenv
import os
import atexit

load_dotenv()

from database import db, init_db
from routes import (
    investments_bp,
    expenses_bp,
    mercadopago_bp,
    claude_ai_bp,
    auth_bp,
    receitas_bp,
    clientes_bp,
    contador_bp,
    audio_bp,
    chat_bp,
    cashflow_bp,
    scenarios_bp,
    anomalies_bp,
    market_alerts_bp,
    knowledge_bp,
    health_score_bp,
    feedback_bp
)

def create_app():
    app = Flask(__name__)

    # Configuracoes
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-dev-secret-key')

    # Database - PostgreSQL do Render em producao, SQLite local para desenvolvimento
    database_url = os.getenv('DATABASE_URL')

    if database_url:
        # Render usa postgres:// mas SQLAlchemy precisa de postgresql://
        if database_url.startswith('postgres://'):
            database_url = database_url.replace('postgres://', 'postgresql://', 1)
    else:
        # Fallback para SQLite em desenvolvimento local
        basedir = os.path.abspath(os.path.dirname(__file__))
        database_url = f'sqlite:///{os.path.join(basedir, "financeiraai.db")}'

    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }

    # JWT Config
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = 86400 * 30  # 30 dias

    # CORS - permitir localhost, IP local e producao
    CORS(app, resources={
        r"/api/*": {
            "origins": "*",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })

    # Inicializar extensoes
    jwt = JWTManager(app)
    init_db(app)

    # Registrar blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(investments_bp, url_prefix='/api/investments')
    app.register_blueprint(expenses_bp, url_prefix='/api/expenses')
    app.register_blueprint(receitas_bp, url_prefix='/api/receitas')
    app.register_blueprint(clientes_bp, url_prefix='/api/clientes')
    app.register_blueprint(mercadopago_bp, url_prefix='/api/mercadopago')
    app.register_blueprint(claude_ai_bp, url_prefix='/api/ai')
    app.register_blueprint(contador_bp, url_prefix='/api/contador')
    app.register_blueprint(audio_bp, url_prefix='/api/audio')
    app.register_blueprint(chat_bp, url_prefix='/api/chat')
    app.register_blueprint(cashflow_bp, url_prefix='/api/cashflow')
    app.register_blueprint(scenarios_bp)  # Routes defined with /api/scenarios in the blueprint
    app.register_blueprint(anomalies_bp, url_prefix='/api/anomalies')
    app.register_blueprint(knowledge_bp, url_prefix='/api/knowledge')
    app.register_blueprint(market_alerts_bp, url_prefix='/api/market')
    app.register_blueprint(health_score_bp)  # Routes defined with /api/health-score in the blueprint
    app.register_blueprint(feedback_bp, url_prefix='/api/feedback')

    # Rota de health check
    @app.route('/api/health')
    def health():
        return jsonify({
            "status": "healthy",
            "database": "connected",
            "environment": os.getenv('FLASK_ENV', 'production')
        })

    # Rota principal
    @app.route('/')
    def index():
        return jsonify({
            "app": "FinanceiraAI API",
            "version": "1.0.0",
            "docs": "/api/health"
        })

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Recurso nao encontrado"}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"error": "Erro interno do servidor"}), 500

    # Initialize scheduler for background jobs (only in production or explicit enable)
    if os.getenv('ENABLE_SCHEDULER', 'true').lower() == 'true':
        try:
            from scheduler import init_scheduler, shutdown_scheduler
            init_scheduler(app)
            # Register shutdown handler
            atexit.register(shutdown_scheduler)
        except Exception as e:
            print(f"Warning: Could not initialize scheduler: {e}")

    return app

app = create_app()

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'
    app.run(host='0.0.0.0', port=port, debug=debug)

#!/usr/bin/env python3
"""
Script para inicializar o banco de dados PostgreSQL do Render
Cria todas as tabelas e um usuario admin de teste
"""

import os
import sys
from dotenv import load_dotenv

# Carregar variaveis de ambiente
load_dotenv()

# Verificar se DATABASE_URL esta configurada
db_url = os.getenv('DATABASE_URL')
if not db_url:
    print("ERRO: DATABASE_URL nao configurada no .env")
    sys.exit(1)

print(f"Conectando ao banco: {db_url[:50]}...")

from app import create_app
from database import db
from models import (
    Usuario, Receita, Despesa, Cliente,
    FraseViral, AtualizacaoViralLog,
    AudioCache, ConfiguracaoUsuario
)

app = create_app()

with app.app_context():
    try:
        # Criar todas as tabelas
        print("Criando tabelas...")
        db.create_all()
        print("Tabelas criadas com sucesso!")

        # Verificar se ja existe um usuario admin
        admin = Usuario.query.filter_by(email='admin@financeiraai.com').first()

        if not admin:
            print("Criando usuario admin de teste...")
            import bcrypt
            senha_hash = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt())

            admin = Usuario(
                nome='Admin FinanceiraAI',
                email='admin@financeiraai.com',
                senha_hash=senha_hash.decode('utf-8'),
                ativo=True
            )
            db.session.add(admin)
            db.session.commit()
            print(f"Usuario admin criado! ID: {admin.id}")
            print("Email: admin@financeiraai.com")
            print("Senha: admin123")

            # Criar configuracao inicial do usuario
            config = ConfiguracaoUsuario(
                usuario_id=admin.id,
                meta_valor=1000000,
                meta_descricao='Primeiro milhao',
                primeiro_acesso=True
            )
            db.session.add(config)
            db.session.commit()
            print("Configuracao inicial criada!")
        else:
            print(f"Usuario admin ja existe! ID: {admin.id}")

        # Listar todas as tabelas criadas
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        tables = inspector.get_table_names()
        print(f"\nTabelas no banco ({len(tables)}):")
        for table in sorted(tables):
            print(f"  - {table}")

        print("\n✅ Banco de dados inicializado com sucesso!")

    except Exception as e:
        print(f"ERRO ao inicializar banco: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

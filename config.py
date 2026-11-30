"""Configurações do site: chave secreta, cookies e banco de dados."""
import os
from dotenv import load_dotenv

load_dotenv()


def configurar(app):
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'sua-chave-provisoria-para-testes')
    app.config['SESSION_COOKIE_SECURE'] = True
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

    # PostgreSQL na nuvem se houver DATABASE_URL, senão SQLite local
    database_url = os.environ.get('DATABASE_URL', 'sqlite:///catalogo.db')

    # Compatibilidade: algumas URLs começam com postgres:// em vez de postgresql://
    if database_url and database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)

    app.config['SQLALCHEMY_DATABASE_URI'] = database_url

    # Mantém conexões com o banco vivas
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_pre_ping': True,
        'pool_recycle': 280,
    }

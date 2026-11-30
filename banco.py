"""Preparação do banco ao iniciar: cria as tabelas e garante o usuário admin."""
import os
from werkzeug.security import generate_password_hash
from extensions import db
from models import User


def preparar_banco():
    db.create_all()

    # Puxa a senha diretamente do arquivo .env
    senha_admin = os.environ.get('ADMIN_PASSWORD')

    admin_existente = User.query.filter_by(username='admin').first()
    if not admin_existente:
        if not senha_admin:
            raise ValueError("A variável ADMIN_PASSWORD não está definida no arquivo .env!")

        novo_admin = User(username='admin', password=generate_password_hash(senha_admin))
        db.session.add(novo_admin)
        db.session.commit()
    else:
        # Se você alterar a senha no .env, ela atualiza no banco ao reiniciar
        if senha_admin:
            admin_existente.password = generate_password_hash(senha_admin)
            db.session.commit()

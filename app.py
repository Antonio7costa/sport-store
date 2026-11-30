"""Ponto de entrada do site. Só liga as peças; as regras ficam nas outras pastas:

    config.py              configurações (chave, cookies, banco)
    extensions.py          db, login, CSRF, limitador
    models.py              tabelas (User, Shirt, ShirtImage)
    banco.py               cria tabelas e o usuário admin ao iniciar
    servicos/precos.py     cálculo e formatação de preços
    servicos/catalogo.py   estoque, consultas e dados da vitrine
    rotas/loja.py          páginas públicas
    rotas/auth.py          login / logout
    rotas/admin.py         painel admin
    rotas/admin_categoria.py   aplicar preço/promoção a uma categoria

Render: gunicorn app:app
"""
import os
from flask import Flask, request, url_for
from werkzeug.middleware.proxy_fix import ProxyFix

# compressão gzip das respostas (pip install flask-compress)
try:
    from flask_compress import Compress
except ImportError:
    Compress = None

from config import configurar
from extensions import db, migrate, csrf, limiter, login_manager
import models  # noqa: F401  (garante que as tabelas sejam registradas)
from banco import preparar_banco
from rotas import loja, auth, admin, admin_categoria


def criar_app():
    app = Flask(__name__)
    configurar(app)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    limiter.init_app(app)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)
    if Compress:
        Compress(app)

    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    # cache no navegador para arquivos da pasta /static (1 ano)
    @app.after_request
    def adicionar_cache_estatico(resp):
        if request.path.startswith('/static/'):
            resp.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
        return resp

    # asset_url('arquivo.css') -> /static/arquivo.css?v=<data de modificação>
    @app.context_processor
    def inject_asset_version():
        def asset_url(filename):
            caminho = os.path.join(app.static_folder, filename)
            try:
                versao = int(os.path.getmtime(caminho))
            except OSError:
                versao = 0
            return url_for('static', filename=filename) + f'?v={versao}'
        return dict(asset_url=asset_url)

    for modulo in (loja, auth, admin, admin_categoria):
        app.register_blueprint(modulo.bp)

    with app.app_context():
        preparar_banco()

    return app


app = criar_app()


if __name__ == '__main__':
    app.run(debug=False)

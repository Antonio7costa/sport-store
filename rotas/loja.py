"""Páginas públicas da loja: home, detalhe da camisa, categorias e promoções."""
from flask import Blueprint, render_template
from sqlalchemy.orm import selectinload
from sqlalchemy import text
from extensions import db
from models import Shirt
from servicos.catalogo import (
    montar_secoes_home, montar_shirt_dict, consultar_catalogo, consultar_promocoes,
)

bp = Blueprint('loja', __name__)


@bp.route('/')
def index():
    secoes = montar_secoes_home()
    return render_template('index.html', secoes=secoes)


@bp.route('/shirt/<int:id>')
def shirt_detail(id):
    shirt = Shirt.query.options(selectinload(Shirt.images)).filter_by(id=id, publicado=True).first_or_404()
    return render_template('shirt_detail.html', shirt=montar_shirt_dict(shirt))


# Rota para filtrar camisas por categoria
@bp.route('/categoria/<string:nome_categoria>')
def filtrar_categoria(nome_categoria):
    shirts = consultar_catalogo(categoria=nome_categoria)
    shirts_list = [montar_shirt_dict(s) for s in shirts]
    return render_template('index.html', shirts=shirts_list, categoria_atual=nome_categoria)


@bp.route('/promocoes')
def ver_promocoes():
    shirts = consultar_promocoes(limite=None)
    shirts_list = [montar_shirt_dict(s) for s in shirts]
    return render_template('index.html', shirts=shirts_list, categoria_atual='Promoções')


@bp.route('/healthz')
def healthz():
    """Verificação leve para o Render: só confirma que o app e o banco respondem."""
    try:
        db.session.execute(text('SELECT 1'))
        return 'ok', 200
    except Exception:
        db.session.rollback()
        return 'erro no banco', 503
"""Painel admin: cadastrar, editar, excluir, publicar e tirar da promoção."""
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required
from sqlalchemy.orm import selectinload

from extensions import db
from models import Shirt, ShirtImage
from servicos.precos import normaliza_preco
from servicos.catalogo import COLUNAS_ESTOQUE, destaque_efetivo

bp = Blueprint('admin', __name__)


# Rota Admin: Gerenciar Catálogo
@bp.route('/admin', methods=['GET', 'POST'])
@login_required
def painel():
    if request.method == 'POST':
        title = request.form.get('title')
        category = request.form.get('category')
        price = normaliza_preco(request.form.get('price'))
        ordem = int(request.form.get('ordem', 0) or 0)
        desconto_pix = float(request.form.get('desconto_pix', 10) or 10)
        preco_pix_manual = normaliza_preco(request.form.get('preco_pix_manual')) or None
        destaque_promocao = request.form.get('destaque_promocao') == 'on'

        estoques = {col: int(request.form.get(col, 0) or 0) for col in COLUNAS_ESTOQUE}

        new_shirt = Shirt(
            title=title,
            category=category,
            price=price,
            ordem=ordem,
            desconto_pix=desconto_pix,
            preco_pix_manual=preco_pix_manual,
            destaque_promocao=destaque_promocao,
            publicado=False,
            **estoques
        )
        db.session.add(new_shirt)
        db.session.commit()

        urls_texto = request.form.get('image_urls', '')
        for url in urls_texto.splitlines():
            url_limpa = url.strip()
            if url_limpa:
                nova_foto = ShirtImage(image_url=url_limpa, shirt_id=new_shirt.id)
                db.session.add(nova_foto)
        db.session.commit()
        return redirect(url_for('admin.painel'))

    todas = Shirt.query.options(selectinload(Shirt.images)).order_by(Shirt.ordem.asc(), Shirt.id.desc()).all()

    pendentes = [s for s in todas if not s.publicado or s.alteracoes_pendentes]
    em_promocao = [s for s in todas if s.publicado and destaque_efetivo(s)]

    categorias_existentes = []
    for s in todas:
        nome = s.category or 'Sem categoria'
        if nome not in categorias_existentes:
            categorias_existentes.append(nome)

    publicadas_por_categoria = []
    for nome in categorias_existentes:
        shirts_categoria = [s for s in todas if s.publicado and (s.category or 'Sem categoria') == nome]
        if shirts_categoria:
            publicadas_por_categoria.append({'nome': nome, 'shirts': shirts_categoria})

    return render_template('admin.html', pendentes=pendentes, em_promocao=em_promocao, publicadas_por_categoria=publicadas_por_categoria)


# Rota para Deletar Produto
@bp.route('/admin/delete/<int:id>', methods=['POST'])
@login_required
def delete_shirt(id):
    shirt = Shirt.query.get_or_404(id)
    db.session.delete(shirt)
    db.session.commit()
    return redirect(url_for('admin.painel'))


# Rota Admin: Editar Camisa Existente
@bp.route('/admin/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_shirt(id):
    shirt = Shirt.query.get_or_404(id)

    if request.method == 'POST':
        novos_dados = {
            'title': request.form.get('title'),
            'category': request.form.get('category'),
            'price': normaliza_preco(request.form.get('price')),
            'ordem': int(request.form.get('ordem', 0) or 0),
            'desconto_pix': float(request.form.get('desconto_pix', 10) or 10),
            'preco_pix_manual': normaliza_preco(request.form.get('preco_pix_manual')) or None,
            'destaque_promocao': request.form.get('destaque_promocao') == 'on',
            **{col: int(request.form.get(col, 0) or 0) for col in COLUNAS_ESTOQUE},
        }

        urls_texto = request.form.get('image_urls', '')
        if urls_texto.strip():
            novos_dados['image_urls'] = [u.strip() for u in urls_texto.splitlines() if u.strip()]

        if shirt.publicado:
            # já está no ar: guarda como rascunho, não mexe no que o cliente vê
            shirt.alteracoes_pendentes = novos_dados
        else:
            # ainda não publicada: pode gravar direto, ninguém vê mesmo
            for campo, valor in novos_dados.items():
                if campo == 'image_urls':
                    ShirtImage.query.filter_by(shirt_id=shirt.id).delete()
                    for url in valor:
                        db.session.add(ShirtImage(image_url=url, shirt_id=shirt.id))
                else:
                    setattr(shirt, campo, valor)

        db.session.commit()
        return redirect(url_for('admin.painel'))

    dados_exibicao = {
        'title': shirt.title,
        'category': shirt.category,
        'price': shirt.price,
        'ordem': shirt.ordem,
        'desconto_pix': shirt.desconto_pix,
        'preco_pix_manual': shirt.preco_pix_manual,
        'destaque_promocao': shirt.destaque_promocao,
        **{col: getattr(shirt, col) for col in COLUNAS_ESTOQUE},
    }
    if shirt.alteracoes_pendentes:
        dados_exibicao.update(shirt.alteracoes_pendentes)

    return render_template('edit_shirt.html', shirt=shirt, dados_exibicao=dados_exibicao)


@bp.route('/admin/publicar', methods=['POST'])
@login_required
def publicar():
    novas = Shirt.query.filter_by(publicado=False).all()
    for camisa in novas:
        camisa.publicado = True

    com_rascunho = [s for s in Shirt.query.all() if s.alteracoes_pendentes]
    for camisa in com_rascunho:
        dados = dict(camisa.alteracoes_pendentes)
        if 'image_urls' in dados:
            ShirtImage.query.filter_by(shirt_id=camisa.id).delete()
            for url in dados.pop('image_urls'):
                db.session.add(ShirtImage(image_url=url, shirt_id=camisa.id))
        for campo, valor in dados.items():
            setattr(camisa, campo, valor)
        camisa.alteracoes_pendentes = None

    db.session.commit()
    flash(f'{len(novas) + len(com_rascunho)} camisa(s) publicada(s) com sucesso!')
    return redirect(url_for('admin.painel'))


@bp.route('/admin/remover-promocao/<int:id>', methods=['POST'])
@login_required
def remover_promocao(id):
    shirt = Shirt.query.get_or_404(id)
    if shirt.publicado:
        dados = dict(shirt.alteracoes_pendentes) if shirt.alteracoes_pendentes else {}
        dados['destaque_promocao'] = False
        shirt.alteracoes_pendentes = dados
    else:
        shirt.destaque_promocao = False
    db.session.commit()
    flash(f'"{shirt.title}" marcada para sair da promoção (fica pendente até você publicar).')
    return redirect(url_for('admin.painel'))

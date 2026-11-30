"""Painel admin: aplicar preço / desconto / promoção a uma categoria inteira
(inclui os campos "somar ao parcelado" e "somar ao PIX")."""
from flask import Blueprint, redirect, url_for, request, flash
from flask_login import login_required

from extensions import db
from models import Shirt
from servicos.precos import parse_valor, formata_real, parse_ajuste, planejar_ajuste_categoria

bp = Blueprint('admin_categoria', __name__)


@bp.route('/admin/aplicar-categoria', methods=['POST'])
@login_required
def aplicar_categoria():
    voltar = redirect(url_for('admin.painel'))

    categoria = request.form.get('categoria', '').strip()
    preco = request.form.get('preco', '').strip()
    preco_pix_manual = request.form.get('preco_pix_manual', '').strip()
    desconto_pix = request.form.get('desconto_pix', '').strip()
    destaque_promocao = 'destaque_promocao' in request.form

    if not categoria:
        flash('Escolha uma categoria.')
        return voltar

    # valores a SOMAR (novos campos)
    try:
        somar_preco = parse_ajuste(request.form.get('somar_preco', '')) or None
        somar_pix = parse_ajuste(request.form.get('somar_pix', '')) or None
    except ValueError:
        flash('Valor para somar inválido. Use números como 20, 20,50 ou -10.')
        return voltar

    # conflitos: não faz sentido definir e somar o mesmo preço
    if somar_preco and preco:
        flash('Use "Preço" OU "Somar ao preço parcelado", não os dois.')
        return voltar
    if somar_pix and (preco_pix_manual or desconto_pix):
        flash('Use "Somar ao PIX" OU o PIX fixo / % de desconto, não os dois.')
        return voltar
    if preco_pix_manual and desconto_pix:
        flash('Use o PIX fixo OU a % de desconto, não os dois.')
        return voltar

    mudancas = {}
    if preco:
        valor = parse_valor(preco)
        if valor <= 0:
            flash('Preço inválido.')
            return voltar
        mudancas['price'] = formata_real(valor)
    if preco_pix_manual:
        valor = parse_valor(preco_pix_manual)
        if valor <= 0:
            flash('Preço PIX inválido.')
            return voltar
        mudancas['preco_pix_manual'] = formata_real(valor)
    if desconto_pix:
        try:
            desc = float(desconto_pix.replace(',', '.'))
        except ValueError:
            flash('Desconto PIX inválido.')
            return voltar
        if not (0 <= desc < 100):
            flash('O desconto PIX deve ficar entre 0 e 99.')
            return voltar
        mudancas['desconto_pix'] = desc
        mudancas['preco_pix_manual'] = None   # % passa a valer
    if destaque_promocao:
        mudancas['destaque_promocao'] = True

    if not mudancas and not somar_preco and not somar_pix:
        flash('Preencha pelo menos um campo para aplicar.')
        return voltar

    shirts = Shirt.query.filter_by(category=categoria).all()
    if not shirts:
        flash(f'Nenhuma camisa na categoria "{categoria}".')
        return voltar

    # calcula tudo antes de gravar: se uma camisa der problema, NADA é alterado
    planos, problemas = planejar_ajuste_categoria(shirts, mudancas, somar_preco, somar_pix)
    if problemas:
        resumo = '; '.join(problemas[:5])
        if len(problemas) > 5:
            resumo += f' (e mais {len(problemas) - 5})'
        flash('Nada foi alterado. ' + resumo)
        return voltar

    for camisa, mud, *_ in planos:
        if camisa.publicado:
            pend = dict(camisa.alteracoes_pendentes or {})
            pend.update(mud)
            camisa.alteracoes_pendentes = pend      # novo dict, para o SQLAlchemy detectar
        else:
            for campo, valor in mud.items():
                setattr(camisa, campo, valor)
    db.session.commit()

    camisa, _, pa, xa, pd, xd = planos[0]
    msg = f'{len(planos)} camisa(s) da categoria "{categoria}" marcada(s).'
    if somar_preco or somar_pix:
        msg += (f' Ex.: {camisa.title}: parcelado {formata_real(pa)} → {formata_real(pd)}; '
                f'PIX {formata_real(xa)} → {formata_real(xd)}.')
    flash(msg)
    return voltar

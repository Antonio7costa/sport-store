"""Tudo que lê, formata e calcula PREÇOS (parcelado, PIX, "somar" por categoria)."""
import math


def formata_real(val):
    return f"R$ {val:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')


def parse_valor(texto):
    if not texto:
        return 0.0
    limpo = texto.replace('R$', '').strip()
    if ',' in limpo:
        limpo = limpo.replace('.', '').replace(',', '.')   # 1.490,90 -> 1490.90
    elif '.' in limpo and len(limpo.rsplit('.', 1)[1]) <= 2:
        pass                                               # 149.90 -> ponto decimal
    else:
        limpo = limpo.replace('.', '')                     # 1.490 -> milhar
    try:
        return float(limpo)
    except ValueError:
        return 0.0


def normaliza_preco(texto):
    valor = parse_valor(texto)
    return formata_real(valor) if valor > 0 else (texto or '')


def parse_ajuste(texto):
    """Lê um valor a SOMAR (aceita negativo). Vazio -> None. Inválido -> ValueError."""
    limpo = (texto or '').replace('R$', '').replace(' ', '').strip()
    if not limpo:
        return None
    if ',' in limpo:
        limpo = limpo.replace('.', '').replace(',', '.')
    elif '.' in limpo and len(limpo.rsplit('.', 1)[1]) > 2:
        limpo = limpo.replace('.', '')
    valor = float(limpo)
    if not math.isfinite(valor):
        raise ValueError('valor inválido')
    return round(valor, 2)


def calcula_preco_pix(valor, pix_manual_txt, desconto_pix):
    """Mesma regra do montar_shirt_dict: PIX fixo (se menor que o preço) ou % de desconto."""
    pix_manual = parse_valor(pix_manual_txt)
    if pix_manual > 0 and 0 < pix_manual < valor:
        return pix_manual
    desconto = desconto_pix if desconto_pix is not None else 10.0
    return valor * (1 - desconto / 100)


def estado_de_preco(camisa):
    """Preço, PIX fixo e % como ficarão depois de publicar (considera o rascunho)."""
    pend = camisa.alteracoes_pendentes or {}
    return {
        'price': pend.get('price', camisa.price),
        'preco_pix_manual': pend.get('preco_pix_manual', camisa.preco_pix_manual),
        'desconto_pix': pend.get('desconto_pix', camisa.desconto_pix),
    }


def planejar_ajuste_categoria(shirts, mudancas, somar_preco, somar_pix):
    """Calcula tudo SEM gravar. Retorna (planos, problemas)."""
    planos, problemas = [], []
    mexe_em_preco = bool(somar_preco or somar_pix or
                         any(k in mudancas for k in ('price', 'preco_pix_manual', 'desconto_pix')))
    for camisa in shirts:
        atual = estado_de_preco(camisa)
        preco_antes = parse_valor(atual['price'])
        pix_antes = calcula_preco_pix(preco_antes, atual['preco_pix_manual'], atual['desconto_pix'])

        if not mexe_em_preco:
            planos.append((camisa, dict(mudancas), preco_antes, pix_antes, preco_antes, pix_antes))
            continue

        if (somar_preco or somar_pix) and preco_antes <= 0:
            problemas.append(f'{camisa.title}: sem preço válido cadastrado')
            continue

        mud = dict(mudancas)
        if somar_preco:
            mud['price'] = formata_real(round(preco_antes + somar_preco, 2))
        if somar_pix:
            mud['preco_pix_manual'] = formata_real(round(pix_antes + somar_pix, 2))

        preco_depois = parse_valor(mud.get('price', atual['price']))
        manual_depois = mud['preco_pix_manual'] if 'preco_pix_manual' in mud else atual['preco_pix_manual']
        desconto_depois = mud.get('desconto_pix', atual['desconto_pix'])
        manual_val = parse_valor(manual_depois)

        if preco_depois <= 0:
            problemas.append(f'{camisa.title}: o preço parcelado ficaria inválido, zerado ou negativo')
            continue
        if somar_pix and manual_val <= 0:
            problemas.append(f'{camisa.title}: o preço PIX ficaria zerado ou negativo')
            continue
        if manual_val > 0 and manual_val >= preco_depois:
            problemas.append(
                f'{camisa.title}: o PIX ({formata_real(manual_val)}) não ficaria menor que '
                f'o parcelado ({formata_real(preco_depois)})')
            continue

        pix_depois = calcula_preco_pix(preco_depois, manual_depois, desconto_depois)
        planos.append((camisa, mud, preco_antes, pix_antes, preco_depois, pix_depois))
    return planos, problemas

"""Catálogo: tamanhos/estoque, consultas ao banco e montagem dos dados que a vitrine mostra."""
from sqlalchemy import case
from sqlalchemy.orm import selectinload

from extensions import db
from models import Shirt
from servicos.precos import formata_real, parse_valor

# ---------------------------------------------------------------------------
# Tamanhos e estoque
# ---------------------------------------------------------------------------
TAMANHOS_ADULTO = ['P', 'M', 'G', 'GG', 'XG']
TAMANHOS_INFANTIL = ['18', '20', '22', '24', '26', '28']
IDADE_TAMANHO = {
    '18': '4-5 anos', '20': '5-6 anos', '22': '6-7 anos',
    '24': '8-9 anos', '26': '10-11 anos', '28': '12-13 anos',
}
COLUNA_ESTOQUE = {
    'P': 'stock_p', 'M': 'stock_m', 'G': 'stock_g', 'GG': 'stock_gg', 'XG': 'stock_xg',
    **{t: f'stock_{t}' for t in TAMANHOS_INFANTIL},
}
COLUNAS_ESTOQUE = list(COLUNA_ESTOQUE.values())


def tamanhos_da_categoria(categoria):
    return TAMANHOS_INFANTIL if categoria == 'Infantil' else TAMANHOS_ADULTO


# ---------------------------------------------------------------------------
# Dados de cada camisa para os templates
# ---------------------------------------------------------------------------
def montar_shirt_dict(shirt):
    valor_numerico = parse_valor(shirt.price)
    pix_manual = parse_valor(shirt.preco_pix_manual)

    if pix_manual > 0 and 0 < pix_manual < valor_numerico:
        preco_pix = pix_manual
        desconto_pix = (1 - pix_manual / valor_numerico) * 100
    else:
        desconto_pix = shirt.desconto_pix if shirt.desconto_pix is not None else 10.0
        preco_pix = valor_numerico * (1 - desconto_pix / 100)

    parcela_4x = valor_numerico / 4 if valor_numerico > 0 else 0.0
    economia_pix = max(valor_numerico - preco_pix, 0.0)

    todos_tamanhos = tamanhos_da_categoria(shirt.category)
    estoque_tamanhos = {tam: getattr(shirt, COLUNA_ESTOQUE[tam]) for tam in todos_tamanhos}
    disponiveis = [tam for tam, qtd in estoque_tamanhos.items() if qtd > 0]

    return {
        'id': shirt.id,
        'title': shirt.title,
        'category': shirt.category,
        'price': formata_real(valor_numerico) if valor_numerico > 0 else shirt.price,
        'preco_pix': formata_real(preco_pix),
        'economia_pix': formata_real(economia_pix),
        'tem_desconto': economia_pix >= 0.01,
        'desconto_pix': desconto_pix,
        'parcela_4x': formata_real(parcela_4x),
        'image_url': shirt.images[0].image_url if shirt.images else '',
        'images': shirt.images,
        'estoque': estoque_tamanhos,
        'todos_tamanhos': todos_tamanhos,
        'idades': IDADE_TAMANHO if shirt.category == 'Infantil' else {},
        'disponiveis': disponiveis
    }


def destaque_efetivo(shirt):
    """Está em promoção? Considera o rascunho pendente, se houver."""
    if shirt.alteracoes_pendentes and 'destaque_promocao' in shirt.alteracoes_pendentes:
        return shirt.alteracoes_pendentes['destaque_promocao']
    return shirt.destaque_promocao


# ---------------------------------------------------------------------------
# Consultas ao banco (só camisas publicadas)
# ---------------------------------------------------------------------------
def consultar_catalogo(categoria=None, limite=None, excluir_ids=None):
    estoque_total = sum(getattr(Shirt, col) for col in COLUNAS_ESTOQUE)

    query = Shirt.query.options(selectinload(Shirt.images)).filter_by(publicado=True)
    if categoria:
        query = query.filter_by(category=categoria)
    if excluir_ids:
        query = query.filter(Shirt.id.notin_(excluir_ids))

    query = query.order_by(
        case(
            (estoque_total > 0, 0),
            else_=1
        ).asc(),
        Shirt.ordem.asc(),
        Shirt.id.desc()
    )

    if limite:
        query = query.limit(limite)

    return query.all()


def consultar_promocoes(limite=10):
    estoque_total = sum(getattr(Shirt, col) for col in COLUNAS_ESTOQUE)

    query = Shirt.query.options(selectinload(Shirt.images)).filter_by(destaque_promocao=True, publicado=True)
    query = query.order_by(
        case(
            (estoque_total > 0, 0),
            else_=1
        ).asc(),
        Shirt.ordem.asc(),
        Shirt.id.desc()
    )

    if limite:
        query = query.limit(limite)

    return query.all()


# ---------------------------------------------------------------------------
# Seções da home
# ---------------------------------------------------------------------------
# Ordem de preferência das categorias na home; qualquer categoria nova cadastrada
# no admin aparece automaticamente no fim, em ordem alfabética.
ORDEM_CATEGORIAS_HOME = ['Brasileiros', 'Internacionais', 'Retrô', 'Regatas', 'Feminino', 'Manga Longa', 'Infantil']


def categorias_para_home():
    linhas = db.session.query(Shirt.category).filter(Shirt.category.isnot(None)).distinct().all()
    existentes = {c[0] for c in linhas if c[0]}
    ordenadas = [c for c in ORDEM_CATEGORIAS_HOME if c in existentes]
    extras = sorted(existentes - set(ORDEM_CATEGORIAS_HOME))
    return ordenadas + extras


def montar_secoes_home(por_categoria=8):
    secoes = []

    promocoes = consultar_promocoes(limite=por_categoria)
    ids_em_promocao = {s.id for s in promocoes}

    if promocoes:
        secoes.append({
            'nome': 'Promoções',
            'shirts': [montar_shirt_dict(s) for s in promocoes]
        })

    for categoria in categorias_para_home():
        shirts = consultar_catalogo(categoria=categoria, limite=por_categoria, excluir_ids=ids_em_promocao)
        if shirts:
            secoes.append({
                'nome': categoria,
                'shirts': [montar_shirt_dict(s) for s in shirts]
            })
    return secoes

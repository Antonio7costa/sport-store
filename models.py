"""Tabelas do banco de dados."""
from flask_login import UserMixin
from extensions import db


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class Shirt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ordem = db.Column(db.Integer, default=0, nullable=False)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=True)
    price = db.Column(db.String(20), nullable=False)
    desconto_pix = db.Column(db.Float, default=10.0, nullable=False)
    preco_pix_manual = db.Column(db.String(20), nullable=True)
    destaque_promocao = db.Column(db.Boolean, default=False, nullable=False)
    publicado = db.Column(db.Boolean, default=True, nullable=False)
    alteracoes_pendentes = db.Column(db.JSON, nullable=True)
    stock_p = db.Column(db.Integer, default=0, nullable=False)
    stock_m = db.Column(db.Integer, default=0, nullable=False)
    stock_g = db.Column(db.Integer, default=0, nullable=False)
    stock_gg = db.Column(db.Integer, default=0, nullable=False)
    stock_xg = db.Column(db.Integer, default=0, nullable=False)
    stock_18 = db.Column(db.Integer, default=0, nullable=False, server_default='0')
    stock_20 = db.Column(db.Integer, default=0, nullable=False, server_default='0')
    stock_22 = db.Column(db.Integer, default=0, nullable=False, server_default='0')
    stock_24 = db.Column(db.Integer, default=0, nullable=False, server_default='0')
    stock_26 = db.Column(db.Integer, default=0, nullable=False, server_default='0')
    stock_28 = db.Column(db.Integer, default=0, nullable=False, server_default='0')
    images = db.relationship('ShirtImage', backref='shirt', cascade='all, delete-orphan', lazy=True)


class ShirtImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    image_url = db.Column(db.String(300), nullable=False)
    shirt_id = db.Column(db.Integer, db.ForeignKey('shirt.id'), nullable=False)

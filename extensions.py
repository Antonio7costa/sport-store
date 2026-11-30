"""Ferramentas compartilhadas (banco, login, CSRF...). Ficam aqui, vazias, para
qualquer arquivo poder importar sem criar import circular. O app.py liga todas."""
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

db = SQLAlchemy()
migrate = Migrate()
csrf = CSRFProtect()
limiter = Limiter(get_remote_address, default_limits=[])   # limitador de tentativas
login_manager = LoginManager()

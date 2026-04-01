from flask import Blueprint, render_template
from models import Hero

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Home page — shows 6 popular heroes."""
    popular_heroes = Hero.query.order_by(Hero.id).limit(6).all()
    return render_template('index.html', heroes=popular_heroes)


@main_bp.route('/about')
def about():
    return render_template('about.html')

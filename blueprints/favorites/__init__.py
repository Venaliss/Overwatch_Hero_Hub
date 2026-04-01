from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from extensions import db
from models import FavoriteHero, Hero

favorites_bp = Blueprint('favorites', __name__)


@favorites_bp.route('/')
@login_required
def index():
    favs = FavoriteHero.query.filter_by(user_id=current_user.id)\
        .order_by(FavoriteHero.added_at.desc()).all()
    return render_template('favorites/index.html', favorites=favs)


@favorites_bp.route('/add/<int:hero_id>', methods=['POST'])
@login_required
def add(hero_id):
    hero = Hero.query.get_or_404(hero_id)
    exists = FavoriteHero.query.filter_by(
        user_id=current_user.id, hero_id=hero_id).first()
    if exists:
        flash(f'{hero.name} уже в избранном.', 'info')
    else:
        fav = FavoriteHero(user_id=current_user.id, hero_id=hero_id)
        db.session.add(fav)
        db.session.commit()
        flash(f'{hero.name} добавлен в избранное!', 'success')
    return redirect(url_for('heroes.details', hero_id=hero_id))


@favorites_bp.route('/remove/<int:hero_id>', methods=['POST'])
@login_required
def remove(hero_id):
    fav = FavoriteHero.query.filter_by(
        user_id=current_user.id, hero_id=hero_id).first()
    if fav:
        db.session.delete(fav)
        db.session.commit()
        flash('Убрано из избранного.', 'info')
    return redirect(url_for('favorites.index'))

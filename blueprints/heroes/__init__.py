from flask import Blueprint, render_template, request, redirect, url_for, flash, make_response
from models import Hero, RoleEnum

heroes_bp = Blueprint('heroes', __name__)


@heroes_bp.route('/')
def index():
    """Hero catalog with filtering. Uses query string + cookie for role filter."""
    search = request.args.get('search', '').strip()
    difficulty_filter = request.args.get('difficulty', '')

    # 'role' comes from query string.
    # Special value "all" means explicit reset (user picked "Все роли").
    # Empty string means not set in query string — fall back to cookie.
    role_qs = request.args.get('role', None)  # None = not in URL at all

    if role_qs == 'all':
        # User explicitly chose "Все роли" → clear cookie, no filter
        role_filter = ''
        clear_cookie = True
    elif role_qs is not None:
        # User chose a specific role from the form
        role_filter = role_qs
        clear_cookie = False
    else:
        # No role param in URL (direct visit) → use cookie
        role_filter = request.cookies.get('last_role_filter', '')
        clear_cookie = False

    query = Hero.query

    if search:
        query = query.filter(Hero.name.ilike(f'%{search}%'))
    if role_filter and role_filter in [r.value for r in RoleEnum]:
        query = query.filter(Hero.role == RoleEnum(role_filter))
    if difficulty_filter and difficulty_filter.isdigit():
        query = query.filter(Hero.difficulty == int(difficulty_filter))

    heroes = query.order_by(Hero.name).all()

    response = make_response(render_template(
        'heroes/index.html',
        heroes=heroes,
        search=search,
        role_filter=role_filter,
        difficulty_filter=difficulty_filter,
        roles=RoleEnum
    ))

    # Update cookie: set new role or delete it on explicit "all"
    if clear_cookie:
        response.delete_cookie('last_role_filter')
    elif role_filter:
        response.set_cookie('last_role_filter', role_filter, max_age=60 * 60 * 24 * 30)

    return response


@heroes_bp.route('/<int:hero_id>')
def details(hero_id):
    hero = Hero.query.get_or_404(hero_id)
    abilities = hero.abilities.order_by('type').all()
    return render_template('heroes/details.html', hero=hero, abilities=abilities)


@heroes_bp.route('/role/<string:role_name>')
def by_role(role_name):
    """Filter heroes by role via URL route."""
    try:
        role = RoleEnum(role_name)
    except ValueError:
        flash('Неизвестная роль.', 'danger')
        return redirect(url_for('heroes.index'))
    heroes = Hero.query.filter_by(role=role).order_by(Hero.name).all()
    return render_template('heroes/index.html',
                           heroes=heroes,
                           role_filter=role_name,
                           search='',
                           difficulty_filter='',
                           roles=RoleEnum)


@heroes_bp.route('/difficulty/<int:level>')
def by_difficulty(level):
    """Filter heroes by difficulty via URL route."""
    if level < 1 or level > 5:
        flash('Сложность должна быть от 1 до 5.', 'danger')
        return redirect(url_for('heroes.index'))
    heroes = Hero.query.filter_by(difficulty=level).order_by(Hero.name).all()
    return render_template('heroes/index.html',
                           heroes=heroes,
                           role_filter='',
                           search='',
                           difficulty_filter=str(level),
                           roles=RoleEnum)

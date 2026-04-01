from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import db
from models import Hero, Ability, User, UserTeam, FavoriteHero, RoleEnum, AbilityType

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """Decorator: restrict access to Admin role only."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('Доступ запрещён. Требуются права администратора.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/')
@login_required
@admin_required
def index():
    """Admin dashboard with statistics."""
    stats = {
        'heroes': Hero.query.count(),
        'users': User.query.count(),
        'teams': UserTeam.query.count(),
        'favorites': FavoriteHero.query.count(),
    }
    recent_heroes = Hero.query.order_by(Hero.created_at.desc()).limit(5).all()
    return render_template('admin/index.html', stats=stats, recent_heroes=recent_heroes)


@admin_bp.route('/heroes')
@login_required
@admin_required
def heroes_list():
    heroes = Hero.query.order_by(Hero.name).all()
    return render_template('admin/heroes_list.html', heroes=heroes)


@admin_bp.route('/heroes/create', methods=['GET', 'POST'])
@login_required
@admin_required
def hero_create():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        role_str = request.form.get('role', '')
        difficulty = request.form.get('difficulty', '1')
        description = request.form.get('description', '').strip()
        health = request.form.get('health', '200')
        armor = request.form.get('armor', '0')
        shield = request.form.get('shield', '0')
        image_url = request.form.get('image_url', '').strip()

        errors = []
        if not name or len(name) < 2 or len(name) > 50:
            errors.append('Имя героя: 2-50 символов.')
        if len(description) < 10 or len(description) > 1000:
            errors.append('Описание: 10-1000 символов.')
        try:
            role = RoleEnum(role_str)
        except ValueError:
            errors.append('Неверная роль.')
            role = RoleEnum.Damage
        if not difficulty.isdigit() or not (1 <= int(difficulty) <= 5):
            errors.append('Сложность: от 1 до 5.')
        if not health.isdigit() or not (1 <= int(health) <= 2000):
            errors.append('Здоровье: от 1 до 2000.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('admin/hero_form.html',
                                   action='create', hero=request.form,
                                   roles=RoleEnum)

        hero = Hero(
            name=name, role=role,
            difficulty=int(difficulty),
            description=description,
            health=int(health),
            armor=int(armor) if armor.isdigit() else 0,
            shield=int(shield) if shield.isdigit() else 0,
            image_url=image_url or None
        )
        db.session.add(hero)
        db.session.commit()
        flash(f'Герой «{name}» создан.', 'success')
        return redirect(url_for('admin.heroes_list'))

    return render_template('admin/hero_form.html',
                           action='create', hero={}, roles=RoleEnum)


@admin_bp.route('/heroes/<int:hero_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def hero_edit(hero_id):
    hero = Hero.query.get_or_404(hero_id)
    if request.method == 'POST':
        hero.name = request.form.get('name', '').strip()
        hero.description = request.form.get('description', '').strip()
        hero.image_url = request.form.get('image_url', '').strip() or None
        try:
            hero.role = RoleEnum(request.form.get('role', ''))
        except ValueError:
            pass
        d = request.form.get('difficulty', '1')
        hero.difficulty = int(d) if d.isdigit() and 1 <= int(d) <= 5 else hero.difficulty
        h = request.form.get('health', '200')
        hero.health = int(h) if h.isdigit() else hero.health
        a = request.form.get('armor', '0')
        hero.armor = int(a) if a.isdigit() else hero.armor
        s = request.form.get('shield', '0')
        hero.shield = int(s) if s.isdigit() else hero.shield
        db.session.commit()
        flash(f'Герой «{hero.name}» обновлён.', 'success')
        return redirect(url_for('admin.heroes_list'))

    return render_template('admin/hero_form.html',
                           action='edit', hero=hero, roles=RoleEnum)


@admin_bp.route('/heroes/<int:hero_id>/delete', methods=['POST'])
@login_required
@admin_required
def hero_delete(hero_id):
    hero = Hero.query.get_or_404(hero_id)
    name = hero.name
    db.session.delete(hero)
    db.session.commit()
    flash(f'Герой «{name}» удалён.', 'info')
    return redirect(url_for('admin.heroes_list'))


@admin_bp.route('/users')
@login_required
@admin_required
def users_list():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users_list.html', users=users)


# ─────────────────────────────────────────────────────────────────
# Ability CRUD
# ─────────────────────────────────────────────────────────────────

@admin_bp.route('/heroes/<int:hero_id>/abilities')
@login_required
@admin_required
def abilities_list(hero_id):
    """List abilities for a hero."""
    hero = Hero.query.get_or_404(hero_id)
    abilities = hero.abilities.order_by(Ability.type).all()
    return render_template('admin/abilities_list.html',
                           hero=hero, abilities=abilities, ability_types=AbilityType)


@admin_bp.route('/heroes/<int:hero_id>/abilities/add', methods=['GET', 'POST'])
@login_required
@admin_required
def ability_add(hero_id):
    """Add a new ability to a hero."""
    hero = Hero.query.get_or_404(hero_id)
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        type_str = request.form.get('type', '')
        description = request.form.get('description', '').strip()
        cooldown_raw = request.form.get('cooldown', '').strip()

        errors = []
        if not name:
            errors.append('Введите название способности.')
        try:
            ability_type = AbilityType(type_str)
        except ValueError:
            errors.append('Неверный тип способности.')
            ability_type = AbilityType.Primary
        if not description:
            errors.append('Введите описание способности.')
        cooldown = None
        if cooldown_raw:
            if cooldown_raw.isdigit() and int(cooldown_raw) > 0:
                cooldown = int(cooldown_raw)
            else:
                errors.append('Перезарядка должна быть положительным числом (или оставьте пустым).')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('admin/ability_form.html',
                                   hero=hero, action='add',
                                   ability={}, ability_types=AbilityType)

        ability = Ability(
            hero_id=hero.id,
            name=name,
            type=ability_type,
            description=description,
            cooldown=cooldown
        )
        db.session.add(ability)
        db.session.commit()
        flash(f'Способность «{name}» добавлена.', 'success')
        return redirect(url_for('admin.abilities_list', hero_id=hero.id))

    return render_template('admin/ability_form.html',
                           hero=hero, action='add',
                           ability={}, ability_types=AbilityType)


@admin_bp.route('/heroes/<int:hero_id>/abilities/<int:ability_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def ability_edit(hero_id, ability_id):
    """Edit an existing ability."""
    hero = Hero.query.get_or_404(hero_id)
    ability = Ability.query.get_or_404(ability_id)

    if request.method == 'POST':
        ability.name = request.form.get('name', '').strip()
        ability.description = request.form.get('description', '').strip()
        cooldown_raw = request.form.get('cooldown', '').strip()
        try:
            ability.type = AbilityType(request.form.get('type', ''))
        except ValueError:
            pass
        ability.cooldown = int(cooldown_raw) if cooldown_raw.isdigit() else None
        db.session.commit()
        flash(f'Способность «{ability.name}» обновлена.', 'success')
        return redirect(url_for('admin.abilities_list', hero_id=hero.id))

    return render_template('admin/ability_form.html',
                           hero=hero, action='edit',
                           ability=ability, ability_types=AbilityType)


@admin_bp.route('/heroes/<int:hero_id>/abilities/<int:ability_id>/delete', methods=['POST'])
@login_required
@admin_required
def ability_delete(hero_id, ability_id):
    """Delete an ability."""
    ability = Ability.query.get_or_404(ability_id)
    name = ability.name
    db.session.delete(ability)
    db.session.commit()
    flash(f'Способность «{name}» удалена.', 'info')
    return redirect(url_for('admin.abilities_list', hero_id=hero_id))

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_required, current_user
from extensions import db
from models import Hero, UserTeam, TeamHero, RoleEnum

teams_bp = Blueprint('teams', __name__)

SESSION_BUILDER_KEY = 'team_builder'  # Session state variable


def get_builder_heroes():
    """Get current team builder heroes from session."""
    ids = session.get(SESSION_BUILDER_KEY, [])
    if not ids:
        return []
    return Hero.query.filter(Hero.id.in_(ids)).all()


@teams_bp.route('/builder')
def builder():
    """Team builder — available to all users, state saved in session."""
    all_heroes = Hero.query.order_by(Hero.name).all()
    builder_ids = session.get(SESSION_BUILDER_KEY, [])
    builder_heroes = [Hero.query.get(hid) for hid in builder_ids if Hero.query.get(hid)]
    return render_template('teams/builder.html',
                           all_heroes=all_heroes,
                           builder_heroes=builder_heroes,
                           builder_ids=builder_ids)


@teams_bp.route('/builder/add/<int:hero_id>', methods=['POST'])
def builder_add(hero_id):
    """Add hero to session builder."""
    hero = Hero.query.get_or_404(hero_id)
    builder_ids = session.get(SESSION_BUILDER_KEY, [])

    if len(builder_ids) >= 5:
        flash('В команде уже 5 героев.', 'warning')
        return redirect(url_for('teams.builder'))

    if hero_id in builder_ids:
        flash(f'{hero.name} уже в команде.', 'warning')
        return redirect(url_for('teams.builder'))

    # Check role limit (max 2 per role)
    current_heroes = [Hero.query.get(hid) for hid in builder_ids]
    role_count = sum(1 for h in current_heroes if h and h.role == hero.role)
    if role_count >= 2:
        flash(f'В команде уже 2 героя роли {hero.role.value}.', 'warning')
        return redirect(url_for('teams.builder'))

    builder_ids.append(hero_id)
    session[SESSION_BUILDER_KEY] = builder_ids
    session.modified = True
    flash(f'{hero.name} добавлен в команду.', 'success')
    return redirect(url_for('teams.builder'))


@teams_bp.route('/builder/remove/<int:hero_id>', methods=['POST'])
def builder_remove(hero_id):
    """Remove hero from session builder."""
    builder_ids = session.get(SESSION_BUILDER_KEY, [])
    if hero_id in builder_ids:
        builder_ids.remove(hero_id)
        session[SESSION_BUILDER_KEY] = builder_ids
        session.modified = True
    return redirect(url_for('teams.builder'))


@teams_bp.route('/builder/clear', methods=['POST'])
def builder_clear():
    """Clear session builder."""
    session.pop(SESSION_BUILDER_KEY, None)
    flash('Команда очищена.', 'info')
    return redirect(url_for('teams.builder'))


@teams_bp.route('/builder/save', methods=['POST'])
@login_required
def builder_save():
    """Save session-built team to DB (auth required)."""
    name = request.form.get('team_name', '').strip()
    description = request.form.get('description', '').strip()
    is_public = request.form.get('is_public') == 'on'

    builder_ids = session.get(SESSION_BUILDER_KEY, [])
    if len(builder_ids) != 5:
        flash('Команда должна состоять ровно из 5 героев.', 'danger')
        return redirect(url_for('teams.builder'))

    if not name:
        flash('Введите название команды.', 'danger')
        return redirect(url_for('teams.builder'))

    # Check 50-team limit
    if current_user.teams.count() >= 50:
        flash('Превышен лимит команд (50).', 'danger')
        return redirect(url_for('teams.my_teams'))

    team = UserTeam(user_id=current_user.id, name=name,
                    description=description, is_public=is_public)
    db.session.add(team)
    db.session.flush()

    for slot, hero_id in enumerate(builder_ids, 1):
        th = TeamHero(team_id=team.id, hero_id=hero_id, slot_number=slot)
        db.session.add(th)

    db.session.commit()
    session.pop(SESSION_BUILDER_KEY, None)
    flash(f'Команда «{name}» сохранена!', 'success')
    return redirect(url_for('teams.my_teams'))


@teams_bp.route('/my')
@login_required
def my_teams():
    """List saved teams (auth required)."""
    teams = current_user.teams.order_by(UserTeam.created_at.desc()).all()
    return render_template('teams/my_teams.html', teams=teams)


@teams_bp.route('/<int:team_id>')
@login_required
def team_detail(team_id):
    """View a saved team."""
    team = UserTeam.query.get_or_404(team_id)
    if team.user_id != current_user.id and not current_user.is_admin():
        flash('Доступ запрещён.', 'danger')
        return redirect(url_for('teams.my_teams'))
    heroes = [th.hero for th in team.heroes.order_by(TeamHero.slot_number).all()]
    return render_template('teams/detail.html', team=team, heroes=heroes)


@teams_bp.route('/<int:team_id>/delete', methods=['POST'])
@login_required
def delete_team(team_id):
    """Delete a team."""
    team = UserTeam.query.get_or_404(team_id)
    if team.user_id != current_user.id and not current_user.is_admin():
        flash('Доступ запрещён.', 'danger')
        return redirect(url_for('teams.my_teams'))
    db.session.delete(team)
    db.session.commit()
    flash('Команда удалена.', 'info')
    return redirect(url_for('teams.my_teams'))


@teams_bp.route('/public')
def public_teams():
    """Public teams listing (extra route #3)."""
    teams = UserTeam.query.filter_by(is_public=True).order_by(UserTeam.created_at.desc()).all()
    return render_template('teams/public.html', teams=teams)


# ── Team Edit ──────────────────────────────────────────────────────────────────

SESSION_EDIT_KEY = 'team_edit_{}'  # session key per team id


@teams_bp.route('/<int:team_id>/edit')
@login_required
def edit_team(team_id):
    """Open team editor — loads current heroes into a per-team session slot."""
    team = UserTeam.query.get_or_404(team_id)
    if team.user_id != current_user.id and not current_user.is_admin():
        flash('Доступ запрещён.', 'danger')
        return redirect(url_for('teams.my_teams'))

    edit_key = SESSION_EDIT_KEY.format(team_id)
    # Initialise session editor with the current team hero ids (in slot order)
    current_ids = [th.hero_id for th in team.heroes.order_by(TeamHero.slot_number).all()]
    session[edit_key] = current_ids
    session.modified = True

    all_heroes = Hero.query.order_by(Hero.name).all()
    editor_heroes = [Hero.query.get(hid) for hid in current_ids if Hero.query.get(hid)]
    return render_template('teams/edit.html',
                           team=team,
                           all_heroes=all_heroes,
                           editor_heroes=editor_heroes,
                           editor_ids=current_ids)


@teams_bp.route('/<int:team_id>/edit/add/<int:hero_id>', methods=['POST'])
@login_required
def edit_add(team_id, hero_id):
    """Add hero to the edit-session roster."""
    team = UserTeam.query.get_or_404(team_id)
    if team.user_id != current_user.id and not current_user.is_admin():
        flash('Доступ запрещён.', 'danger')
        return redirect(url_for('teams.my_teams'))

    hero = Hero.query.get_or_404(hero_id)
    edit_key = SESSION_EDIT_KEY.format(team_id)
    editor_ids = session.get(edit_key, [])

    if len(editor_ids) >= 5:
        flash('В команде уже 5 героев.', 'warning')
    elif hero_id in editor_ids:
        flash(f'{hero.name} уже в команде.', 'warning')
    else:
        current_heroes = [Hero.query.get(hid) for hid in editor_ids]
        role_count = sum(1 for h in current_heroes if h and h.role == hero.role)
        if role_count >= 2:
            flash(f'В команде уже 2 героя роли {hero.role.value}.', 'warning')
        else:
            editor_ids.append(hero_id)
            session[edit_key] = editor_ids
            session.modified = True
            flash(f'{hero.name} добавлен.', 'success')

    return redirect(url_for('teams.edit_team', team_id=team_id))


@teams_bp.route('/<int:team_id>/edit/remove/<int:hero_id>', methods=['POST'])
@login_required
def edit_remove(team_id, hero_id):
    """Remove hero from the edit-session roster."""
    team = UserTeam.query.get_or_404(team_id)
    if team.user_id != current_user.id and not current_user.is_admin():
        flash('Доступ запрещён.', 'danger')
        return redirect(url_for('teams.my_teams'))

    edit_key = SESSION_EDIT_KEY.format(team_id)
    editor_ids = session.get(edit_key, [])
    if hero_id in editor_ids:
        editor_ids.remove(hero_id)
        session[edit_key] = editor_ids
        session.modified = True
    return redirect(url_for('teams.edit_team', team_id=team_id))


@teams_bp.route('/<int:team_id>/edit/save', methods=['POST'])
@login_required
def edit_save(team_id):
    """Persist the edited roster + metadata to the database."""
    team = UserTeam.query.get_or_404(team_id)
    if team.user_id != current_user.id and not current_user.is_admin():
        flash('Доступ запрещён.', 'danger')
        return redirect(url_for('teams.my_teams'))

    edit_key = SESSION_EDIT_KEY.format(team_id)
    editor_ids = session.get(edit_key, [])

    name = request.form.get('team_name', '').strip()
    description = request.form.get('description', '').strip()
    is_public = request.form.get('is_public') == 'on'

    if not name:
        flash('Введите название команды.', 'danger')
        return redirect(url_for('teams.edit_team', team_id=team_id))
    if len(editor_ids) != 5:
        flash('Команда должна состоять ровно из 5 героев.', 'danger')
        return redirect(url_for('teams.edit_team', team_id=team_id))

    # Update metadata
    team.name = name
    team.description = description
    team.is_public = is_public

    # Replace hero slots
    TeamHero.query.filter_by(team_id=team.id).delete()
    for slot, hero_id in enumerate(editor_ids, 1):
        db.session.add(TeamHero(team_id=team.id, hero_id=hero_id, slot_number=slot))

    db.session.commit()
    session.pop(edit_key, None)
    flash(f'Команда «{team.name}» обновлена!', 'success')
    return redirect(url_for('teams.my_teams'))


@teams_bp.route('/<int:team_id>/edit/cancel', methods=['POST'])
@login_required
def edit_cancel(team_id):
    """Discard edits — clear session and go back."""
    edit_key = SESSION_EDIT_KEY.format(team_id)
    session.pop(edit_key, None)
    flash('Редактирование отменено.', 'info')
    return redirect(url_for('teams.my_teams'))

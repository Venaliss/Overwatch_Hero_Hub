from flask import Blueprint, render_template, redirect, url_for, flash, request, session, make_response
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db, bcrypt
from models import User, UserRole

account_bp = Blueprint('account', __name__)


@account_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        errors = []
        if not username or len(username) < 3:
            errors.append('Имя пользователя должно быть не менее 3 символов.')
        if not email or '@' not in email:
            errors.append('Введите корректный email.')
        if len(password) < 6:
            errors.append('Пароль должен быть не менее 6 символов.')
        if password != confirm:
            errors.append('Пароли не совпадают.')
        if User.query.filter_by(username=username).first():
            errors.append('Это имя пользователя уже занято.')
        if User.query.filter_by(email=email).first():
            errors.append('Этот email уже зарегистрирован.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('account/register.html', username=username, email=email)

        hashed = bcrypt.generate_password_hash(password).decode('utf-8')
        user = User(username=username, email=email,
                    password_hash=hashed, role=UserRole.User)
        db.session.add(user)
        db.session.commit()
        flash('Регистрация успешна! Войдите в систему.', 'success')
        return redirect(url_for('account.login'))

    return render_template('account/register.html', username='', email='')


@account_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember_me') == 'on'

        user = User.query.filter_by(username=username).first()
        if user and bcrypt.check_password_hash(user.password_hash, password):
            login_user(user, remember=remember)
            session.permanent = True
            from datetime import datetime
            session['last_login'] = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
            flash(f'Добро пожаловать, {user.username}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.index'))
        else:
            flash('Неверное имя пользователя или пароль.', 'danger')

    return render_template('account/login.html')


@account_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    session.clear()
    # Build redirect response and explicitly delete the remember-me cookie
    response = make_response(redirect(url_for('main.index')))
    response.delete_cookie('remember_token')
    flash('Вы вышли из системы.', 'info')
    return response


@account_bp.route('/profile')
@login_required
def profile():
    last_login = session.get('last_login', 'Неизвестно')
    return render_template('account/profile.html', last_login=last_login)

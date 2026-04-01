from flask import Flask
from config import Config
from extensions import db, login_manager, bcrypt, migrate


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Init extensions
    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    migrate.init_app(app, db)

    # Register @login_manager.user_loader (must come after login_manager.init_app)
    import user_loader  # noqa: F401

    login_manager.login_view = 'account.login'
    login_manager.login_message = 'Пожалуйста, войдите для доступа к этой странице.'
    login_manager.login_message_category = 'warning'

    # Register blueprints (MVC Controllers)
    from blueprints.heroes import heroes_bp
    from blueprints.teams import teams_bp
    from blueprints.admin import admin_bp
    from blueprints.account import account_bp
    from blueprints.favorites import favorites_bp
    from blueprints.main import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(heroes_bp, url_prefix='/heroes')
    app.register_blueprint(teams_bp, url_prefix='/teams')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(account_bp, url_prefix='/account')
    app.register_blueprint(favorites_bp, url_prefix='/favorites')

    # Create DB tables + default admin user
    with app.app_context():
        db.create_all()
        _create_admin()

    return app


def _create_admin():
    """Create a default admin account if none exists."""
    from models import User, UserRole
    from extensions import bcrypt as _bcrypt
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            email='admin@overwatch.hub',
            password_hash=_bcrypt.generate_password_hash('admin123').decode('utf-8'),
            role=UserRole.Admin
        )
        db.session.add(admin)
        db.session.commit()
        print('[app] Default admin created: admin / admin123')


if __name__ == '__main__':
    app = create_app()
    #app.run(debug=True)
    app.run(host='0.0.0.0', port=5000, debug=False)

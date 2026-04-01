import enum
from datetime import datetime
from flask_login import UserMixin
from extensions import db


# ── Enums ──────────────────────────────────────────────────────────────────────

class RoleEnum(enum.Enum):
    Tank = "Tank"
    Damage = "Damage"
    Support = "Support"


class AbilityType(enum.Enum):
    Passive = "Passive"
    Primary = "Primary"
    Secondary = "Secondary"
    Ultimate = "Ultimate"


class UserRole(enum.Enum):
    Guest = "Guest"
    User = "User"
    Admin = "Admin"


# ── Models ─────────────────────────────────────────────────────────────────────

class User(db.Model, UserMixin):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(UserRole), default=UserRole.User, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    teams = db.relationship('UserTeam', backref='owner', lazy='dynamic', cascade='all, delete-orphan')
    favorites = db.relationship('FavoriteHero', backref='user', lazy='dynamic', cascade='all, delete-orphan')

    def is_admin(self):
        return self.role == UserRole.Admin

    def __repr__(self):
        return f'<User {self.username}>'


class Hero(db.Model):
    __tablename__ = 'heroes'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    role = db.Column(db.Enum(RoleEnum), nullable=False)
    difficulty = db.Column(db.Integer, nullable=False, default=1)  # 1-5
    description = db.Column(db.Text, nullable=False)
    health = db.Column(db.Integer, nullable=False, default=200)
    armor = db.Column(db.Integer, default=0)
    shield = db.Column(db.Integer, default=0)
    image_url = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    abilities = db.relationship('Ability', backref='hero', lazy='dynamic', cascade='all, delete-orphan')
    team_slots = db.relationship('TeamHero', backref='hero', lazy='dynamic', cascade='all, delete-orphan')
    favorited_by = db.relationship('FavoriteHero', backref='hero', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Hero {self.name}>'


class Ability(db.Model):
    __tablename__ = 'abilities'

    id = db.Column(db.Integer, primary_key=True)
    hero_id = db.Column(db.Integer, db.ForeignKey('heroes.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.Enum(AbilityType), nullable=False)
    description = db.Column(db.Text, nullable=False)
    cooldown = db.Column(db.Integer, nullable=True)  # seconds

    def __repr__(self):
        return f'<Ability {self.name}>'


class UserTeam(db.Model):
    __tablename__ = 'user_teams'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_public = db.Column(db.Boolean, default=False)

    heroes = db.relationship('TeamHero', backref='team', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<UserTeam {self.name}>'


class TeamHero(db.Model):
    __tablename__ = 'team_heroes'

    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('user_teams.id'), nullable=False)
    hero_id = db.Column(db.Integer, db.ForeignKey('heroes.id'), nullable=False)
    slot_number = db.Column(db.Integer, nullable=False)  # 1-5

    def __repr__(self):
        return f'<TeamHero team={self.team_id} hero={self.hero_id}>'


class FavoriteHero(db.Model):
    __tablename__ = 'favorite_heroes'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    hero_id = db.Column(db.Integer, db.ForeignKey('heroes.id'), nullable=False)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<FavoriteHero user={self.user_id} hero={self.hero_id}>'

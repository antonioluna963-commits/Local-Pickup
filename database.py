from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


# User accounts
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    # Player profile
    position = db.Column(db.String(30), default='Any')
    skill_level = db.Column(db.String(30), default='Beginner')
    favorite_team = db.Column(db.String(80), default='')

    def set_password(self, password):
        self.password_hash = generate_password_hash(
            password, method='pbkdf2:sha256:600000'
        )

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# Soccer games
class Game(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    location = db.Column(db.String(150), nullable=False)
    date = db.Column(db.String(10), nullable=False)
    time = db.Column(db.String(5), nullable=False)
    level = db.Column(db.String(30), nullable=False)
    description = db.Column(db.Text)
    max_players = db.Column(db.Integer, default=14)
    game_format = db.Column(db.Integer, default=7)
    substitutes = db.Column(db.Integer, default=0)

    players = db.relationship(
        'Player', backref='game',
        cascade='all, delete-orphan'
    )


# Players joining games
class Player(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    game_id = db.Column(
        db.Integer, db.ForeignKey('game.id'), nullable=False
    )

    name = db.Column(db.String(80), nullable=False)

    user_id = db.Column(
        db.Integer, db.ForeignKey('user.id'), nullable=True
    )

    # Player position and skill for the game
    position = db.Column(db.String(30), default='Any')
    skill_level = db.Column(db.String(30), default='Beginner')
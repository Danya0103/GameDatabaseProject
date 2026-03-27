from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///games.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)

# Таблиця-посередник для Many-to-Many (Гравець <-> Гра)
player_games = db.Table('player_games',
                        db.Column('gamer_id', db.Integer, db.ForeignKey('gamer.id'), primary_key=True),
                        db.Column('game_id', db.Integer, db.ForeignKey('game.id'), primary_key=True)
                        )


# 1. Розробник (One-to-Many до Game)
class GameDeveloper(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    # Поле для 2-ї міграції
    country = db.Column(db.String(50))
    games = db.relationship('Game', backref='developer', lazy=True)


# 2. Гра
class Game(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    # Поле для 3-ї міграції
    genre = db.Column(db.String(50))
    developer_id = db.Column(db.Integer, db.ForeignKey('game_developer.id'), nullable=False)


# 3. Гравець (One-to-One до Profile, Many-to-Many до Game)
class Gamer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nickname = db.Column(db.String(50), nullable=False)
    # One-to-One
    profile = db.relationship('Profile', backref='gamer', uselist=False)
    # Many-to-Many
    played_games = db.relationship('Game', secondary=player_games, backref='players')


# 4. Профіль
class Profile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bio = db.Column(db.String(255))
    gamer_id = db.Column(db.Integer, db.ForeignKey('gamer.id'), unique=True, nullable=False)


# --- МАРШРУТИ ---

@app.route('/seed')
def seed():
    db.drop_all()  # Очистка для тестів
    db.create_all()

    dev = GameDeveloper(name="CD Projekt Red", country="Poland")
    game1 = Game(title="The Witcher 3", genre="RPG", developer=dev)
    game2 = Game(title="Cyberpunk 2077", genre="Action RPG", developer=dev)

    gamer = Gamer(nickname="Geralt_UA")
    profile = Profile(bio="Pro player from Rivia", gamer=gamer)

    gamer.played_games.append(game1)
    gamer.played_games.append(game2)

    db.session.add_all([dev, game1, game2, gamer, profile])
    db.session.commit()
    return "Дані успішно завантажені!"


@app.route('/view')
def view():
    devs = GameDeveloper.query.all()
    games = Game.query.all()
    gamers = Gamer.query.all()

    data = {
        "developers": [{"name": d.name, "games": [g.title for g in d.games]} for d in devs],
        "games_and_players": [{"game": g.title, "players": [p.nickname for p in g.players]} for g in games],
        "gamers_and_profiles": [{"nick": g.nickname, "bio": g.profile.bio if g.profile else "No bio"} for g in gamers]
    }
    return jsonify(data)


if __name__ == '__main__':
    app.run(debug=True)
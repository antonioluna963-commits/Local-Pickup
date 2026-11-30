import os
import secrets
import random
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_wtf.csrf import CSRFProtect
from database import db, Game, Player, User

LEVELS = ['All Levels', 'Beginner', 'Intermediate', 'Advanced']

POSITIONS = ['Any', 'Goalkeeper', 'Defender', 'Midfielder', 'Forward']

SKILL_LEVELS = ['Beginner', 'Intermediate', 'Advanced']

SKILL_POINTS = {
    'Beginner': 1,
    'Intermediate': 2,
    'Advanced': 3
}


def create_app(config=None):
    app = Flask(__name__)
    uri = os.getenv('DATABASE_URL', 'sqlite:///pickup.db')

    if uri.startswith('postgres://'):
        uri = uri.replace('postgres://', 'postgresql://', 1)

    app.config.update(
        SQLALCHEMY_DATABASE_URI=uri,
        SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.getenv('RENDER') == 'true'
    )

    if config:
        app.config.update(config)

    CSRFProtect(app)
    db.init_app(app)

    with app.app_context():
        db.create_all()

    # Game status
    @app.context_processor
    def helpers():
        def status(game):
            if datetime.fromisoformat(
                game.date + 'T' + game.time
            ) <= datetime.now():
                return 'Completed'

            if len(game.players) >= game.max_players:
                return 'Full'

            return 'Upcoming'

        return dict(
            status=status,
            levels=LEVELS,
            positions=POSITIONS,
            skill_levels=SKILL_LEVELS
        )

    # Homepage
    @app.route('/')
    def home():
        total = Game.query.count()
        total_players = Player.query.count()

        upcoming = Game.query.filter(
            Game.date >= datetime.now().strftime('%Y-%m-%d')
        ).order_by(Game.date, Game.time).all()

        upcoming = [
            game for game in upcoming
            if datetime.fromisoformat(
                game.date + 'T' + game.time
            ) > datetime.now()
        ]

        return render_template(
            'index.html',
            total=total,
            total_players=total_players,
            upcoming=upcoming[:3],
            upcoming_count=len(upcoming)
        )

    # Find and filter games
    @app.route('/games')
    def games():
        search = request.args.get('search', '').strip()
        level = request.args.get('level', '')

        query = Game.query.filter(
            Game.location.ilike('%' + search + '%')
        )

        if level:
            query = query.filter_by(level=level)

        return render_template(
            'games.html',
            games=query.order_by(Game.date, Game.time).all(),
            search=search,
            level=level
        )

    # Create a game
    @app.route('/create', methods=['GET', 'POST'])
    def create():

        if not session.get('user_id'):
            flash('Please login before creating a game.')
            return redirect(url_for('login'))

        if request.method == 'POST':
            location = request.form.get('location', '').strip()
            date = request.form.get('date', '')
            time = request.form.get('time', '')
            level = request.form.get('level', '')

            try:
                game_format = int(request.form.get('game_format', 7))
                substitutes = int(request.form.get('substitutes', 0))

                limit = (game_format * 2) + substitutes

                game_time = datetime.strptime(
                    date + 'T' + time, '%Y-%m-%dT%H:%M'
                )

                valid = game_time > datetime.now()

                if (not valid
                    or game_format not in [5, 7, 9, 11]
                    or substitutes not in [0, 2, 4, 6, 8]
                    or not 0 < len(location) <= 150
                    or level not in LEVELS):
                    raise ValueError()

            except ValueError:
                flash('Enter valid game information.')
                return render_template('create.html'), 400

            game = Game(
                location=location,
                date=game_time.strftime('%Y-%m-%d'),
                time=game_time.strftime('%H:%M'),
                level=level,
                max_players=limit,
                game_format=game_format,
                substitutes=substitutes,
                description=request.form.get('description', '')[:1000]
            )

            db.session.add(game)
            db.session.commit()

            flash('Game created successfully!')
            return redirect(url_for('details', game_id=game.id))

        return render_template('create.html')

    # Game details
    @app.route('/games/<int:game_id>')
    def details(game_id):
        return render_template(
            'details.html',
            game=db.get_or_404(Game, game_id)
        )

    # Join a game
    @app.route('/join/<int:game_id>', methods=['GET', 'POST'])
    def join(game_id):

        if not session.get('user_id'):
            flash('Please login before joining a game.')
            return redirect(url_for('login'))

        user = db.session.get(User, session['user_id'])

        if not user:
            session.clear()
            return redirect(url_for('login'))

        game = db.get_or_404(Game, game_id)

        if request.method == 'POST':
            name = request.form.get('name', '').strip()

            position = request.form.get(
                'position', user.position or 'Any'
            )

            if position not in POSITIONS:
                flash('Select a valid position.')
                return redirect(url_for('join', game_id=game.id))

            if (not name or len(name) > 80
                or len(game.players) >= game.max_players
                or datetime.fromisoformat(
                    game.date + 'T' + game.time
                ) <= datetime.now()
                or any(p.name.lower() == name.lower()
                       for p in game.players)):

                flash('Unable to join. Check the name and available spots.')
                return redirect(url_for('details', game_id=game.id))

            if Player.query.filter_by(
                game_id=game.id,
                user_id=session['user_id']
            ).first():

                flash('You already joined this game.')
                return redirect(url_for('details', game_id=game.id))

            player = Player(
                game_id=game.id,
                name=name,
                user_id=session['user_id'],
                position=position,
                skill_level=user.skill_level or 'Beginner'
            )

            db.session.add(player)
            db.session.commit()

            flash('You successfully joined the game!')
            return redirect(url_for('details', game_id=game.id))

        return render_template(
            'join.html',
            game=game,
            user=user
        )

    # Leave a game
    @app.route('/leave/<int:player_id>', methods=['POST'])
    def leave(player_id):
        player = db.get_or_404(Player, player_id)
        user_id = session.get('user_id')

        if not user_id or player.user_id != user_id:
            flash('You cannot remove another player.')
            return redirect(url_for('my_games'))

        game_id = player.game_id

        db.session.delete(player)
        db.session.commit()

        flash('You left the game.')
        return redirect(url_for('details', game_id=game_id))

    # View joined games
    @app.route('/my-games')
    def my_games():

        if not session.get('user_id'):
            flash('Please login to view your games.')
            return redirect(url_for('login'))

        players = Player.query.filter_by(
            user_id=session['user_id']
        ).all()

        games = Game.query.filter(
            Game.id.in_([player.game_id for player in players])
        ).order_by(Game.date, Game.time).all()

        return render_template('my_games.html', games=games)

    # Player profile
    @app.route('/profile', methods=['GET', 'POST'])
    def profile():

        if not session.get('user_id'):
            flash('Please login to view your profile.')
            return redirect(url_for('login'))

        user = db.session.get(User, session['user_id'])

        if not user:
            session.clear()
            return redirect(url_for('login'))

        if request.method == 'POST':

            position = request.form.get('position', 'Any')
            skill_level = request.form.get('skill_level', 'Beginner')
            favorite_team = request.form.get('favorite_team', '').strip()

            if (position not in POSITIONS
                or skill_level not in SKILL_LEVELS
                or len(favorite_team) > 80):

                flash('Enter valid profile information.')
                return render_template('profile.html', user=user), 400

            user.position = position
            user.skill_level = skill_level
            user.favorite_team = favorite_team

            db.session.commit()

            flash('Profile updated successfully!')
            return redirect(url_for('profile'))

        return render_template('profile.html', user=user)

    # Automatic team generator
    @app.route('/games/<int:game_id>/teams')
    def teams(game_id):

        game = db.get_or_404(Game, game_id)

        players = Player.query.filter_by(
            game_id=game.id
        ).order_by(Player.id).all()

        if len(players) < 2:
            flash('At least two players are needed to generate teams.')
            return redirect(url_for('details', game_id=game.id))

        # Separate starting players and substitutes
        starter_limit = game.game_format * 2

        starters = players[:starter_limit]
        substitutes = players[starter_limit:]

        # Shuffle players before balancing teams
        random.shuffle(starters)

        starters.sort(
            key=lambda p: SKILL_POINTS.get(p.skill_level, 1),
            reverse=True
        )

        blue_team = []
        red_team = []

        blue_score = 0
        red_score = 0

        blue_limit = (len(starters) + 1) // 2
        red_limit = len(starters) // 2

        for player in starters:

            points = SKILL_POINTS.get(player.skill_level, 1)

            blue_position = sum(
                p.position == player.position for p in blue_team
            )

            red_position = sum(
                p.position == player.position for p in red_team
            )

            blue_weight = blue_score + blue_position
            red_weight = red_score + red_position

            if len(blue_team) >= blue_limit:
                red_team.append(player)
                red_score += points

            elif len(red_team) >= red_limit:
                blue_team.append(player)
                blue_score += points

            elif blue_weight <= red_weight:
                blue_team.append(player)
                blue_score += points

            else:
                red_team.append(player)
                red_score += points

        # Arrange players by position
        position_order = {
            'Goalkeeper': 0,
            'Defender': 1,
            'Midfielder': 2,
            'Forward': 3,
            'Any': 4
        }

        blue_team.sort(
            key=lambda p: position_order.get(p.position, 4)
        )

        red_team.sort(
            key=lambda p: position_order.get(p.position, 4)
        )

        # Divide substitutes between teams
        blue_subs = substitutes[::2]
        red_subs = substitutes[1::2]

        return render_template(
            'teams.html',
            game=game,
            blue_team=blue_team,
            red_team=red_team,
            blue_subs=blue_subs,
            red_subs=red_subs,
            blue_score=blue_score,
            red_score=red_score
        )

    # Register a new account
    @app.route('/register', methods=['GET', 'POST'])
    def register():

        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            confirm = request.form.get('confirm_password', '')

            if not username or len(username) > 80:
                flash('Enter a valid username.')

            elif len(password) < 8 or len(password) > 128:
                flash('Password must be between 8 and 128 characters.')

            elif password != confirm:
                flash('Passwords do not match.')

            elif User.query.filter_by(username=username).first():
                flash('Username is already taken.')

            else:
                user = User(username=username)
                user.set_password(password)

                db.session.add(user)
                db.session.commit()

                flash('Account created successfully!')
                return redirect(url_for('login'))

        return render_template('register.html')

    # Login to an account
    @app.route('/login', methods=['GET', 'POST'])
    def login():

        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')

            user = User.query.filter_by(username=username).first()

            if user and len(password) <= 128 and user.check_password(password):
                session.clear()

                session['user_id'] = user.id
                session['username'] = user.username

                flash('Welcome back, ' + user.username + '!')
                return redirect(url_for('home'))

            flash('Incorrect username or password.')

        return render_template('login.html')

    # Logout of an account
    @app.route('/logout', methods=['POST'])
    def logout():
        session.clear()
        flash('You have been logged out.')
        return redirect(url_for('home'))

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=False, port=5002)
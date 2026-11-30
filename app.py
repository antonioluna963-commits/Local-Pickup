
import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session
from database import db, Game, Player , User
from sqlalchemy import func
import secrets

LEVELS = ['All Levels', 'Beginner', 'Intermediate', 'Advanced']

def create_app(config=None):
    app = Flask(__name__)
    uri = os.getenv('DATABASE_URL', 'sqlite:///pickup.db')

    if uri.startswith('postgres://'):
        uri = uri.replace('postgres://', 'postgresql://', 1)

    app.config.update(
        SQLALCHEMY_DATABASE_URI=uri,
        SECRET_KEY=os.environ.get('SECRET_KEY', 'pickup-soccer-local-dev')
    )

    if config:
        app.config.update(config)

    db.init_app(app)

    with app.app_context():
        db.create_all()

    @app.context_processor
    def helpers():
        def status(game):
            if datetime.fromisoformat(game.date + 'T' + game.time) < datetime.now():
                return 'Completed'

            return 'Full' if len(game.players) >= game.max_players else 'Upcoming'

        return dict(status=status, levels=LEVELS)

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

        query = Game.query.filter(Game.location.ilike('%' + search + '%'))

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
        if request.method == 'POST':
            location = request.form.get('location', '').strip()
            date = request.form.get('date', '')
            time = request.form.get('time', '')
            level = request.form.get('level', '')

            try:
                game_format = int(request.form.get('game_format', 7))
                substitutes = int(request.form.get('substitutes', 0))

                limit = (game_format * 2) + substitutes

                valid = datetime.fromisoformat(
                    date + 'T' + time
                ) > datetime.now()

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
                date=date,
                time=time,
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

        game = db.get_or_404(Game, game_id)

        if request.method == 'POST':
            name = request.form.get('name', '').strip()

            if (not name or len(name) > 80
                or len(game.players) >= game.max_players
                or datetime.fromisoformat(game.date + 'T' + game.time) < datetime.now()
                or any(p.name.lower() == name.lower() for p in game.players)):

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
                user_id=session['user_id']
            )

            db.session.add(player)
            db.session.commit()

            flash('You successfully joined the game!')
            return redirect(url_for('details', game_id=game.id))

        return render_template('join.html', game=game)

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


    
    # Register a new account
    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            confirm = request.form.get('confirm_password', '')

            if not username or len(username) > 80:
                flash('Enter a valid username.')
            elif len(password) < 8:
                flash('Password must be at least 8 characters.')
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

            if user and user.check_password(password):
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
    app.run(debug=True, port=5002) 

from app import create_app
from database import db, User, Player


def test_game_flow():

    app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'WTF_CSRF_ENABLED': False,
        'SESSION_COOKIE_SECURE': False
    })

    client = app.test_client()

    # Test homepage
    assert client.get('/').status_code == 200

    # Test registration
    response = client.post('/register', data={
        'username': 'Alex',
        'password': 'test12345',
        'confirm_password': 'test12345'
    }, follow_redirects=True)

    assert b'Account created successfully' in response.data

    # Test login
    response = client.post('/login', data={
        'username': 'Alex',
        'password': 'test12345'
    }, follow_redirects=True)

    assert b'Welcome back' in response.data

    # Test player profile
    response = client.post('/profile', data={
        'position': 'Midfielder',
        'skill_level': 'Intermediate',
        'favorite_team': 'Manchester United'
    }, follow_redirects=True)

    assert b'Profile updated successfully' in response.data

    # Check saved profile
    with app.app_context():
        user = User.query.filter_by(username='Alex').first()

        assert user.position == 'Midfielder'
        assert user.skill_level == 'Intermediate'
        assert user.favorite_team == 'Manchester United'

    # Test creating a game
    response = client.post('/create', data={
        'location': 'Test Park',
        'date': '2099-01-01',
        'time': '12:00',
        'level': 'Beginner',
        'game_format': '7',
        'substitutes': '4',
        'description': 'Test soccer game'
    }, follow_redirects=True)

    assert b'Test Park' in response.data
    assert b'7v7' in response.data
    assert b'Total Capacity: 18' in response.data

    # Test searching
    assert b'Test Park' in client.get(
        '/games?search=Test'
    ).data

    # Test joining with a position
    response = client.post('/join/1', data={
        'name': 'Alex',
        'position': 'Forward'
    }, follow_redirects=True)

    assert b'You successfully joined' in response.data

    # Check saved player information
    with app.app_context():
        player = Player.query.filter_by(name='Alex').first()

        assert player.position == 'Forward'
        assert player.skill_level == 'Intermediate'

    # Test My Games
    assert b'Test Park' in client.get('/my-games').data

    # Test logout
    client.post('/logout')

    # Register another player
    client.post('/register', data={
        'username': 'Carlos',
        'password': 'test12345',
        'confirm_password': 'test12345'
    })

    # Login as Carlos
    client.post('/login', data={
        'username': 'Carlos',
        'password': 'test12345'
    })

    # Update Carlos's profile
    client.post('/profile', data={
        'position': 'Defender',
        'skill_level': 'Advanced',
        'favorite_team': 'Cruz Azul'
    })

    # Join the same game
    client.post('/join/1', data={
        'name': 'Carlos',
        'position': 'Defender'
    })

    # Test automatic team generator
    response = client.get('/games/1/teams')

    assert response.status_code == 200
    assert b'Blue Team' in response.data
    assert b'Red Team' in response.data
    assert b'Alex' in response.data
    assert b'Carlos' in response.data

    # Login as Alex again
    client.post('/logout')

    client.post('/login', data={
        'username': 'Alex',
        'password': 'test12345'
    })

    # Test leaving
    response = client.post(
        '/leave/1',
        follow_redirects=True
    )

    assert b'You left' in response.data

    # Test logout
    response = client.post(
        '/logout',
        follow_redirects=True
    )

    assert b'You have been logged out' in response.data


def test_csrf_protection():

    app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'WTF_CSRF_ENABLED': True
    })

    client = app.test_client()

    # Reject forms without a security token
    response = client.post('/register', data={
        'username': 'Alex',
        'password': 'test12345',
        'confirm_password': 'test12345'
    })

    assert response.status_code == 400
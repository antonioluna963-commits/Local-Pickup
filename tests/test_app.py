
from app import create_app

def test_game_flow():

    app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:'
    })

    client = app.test_client()

    # Test homepage
    assert client.get('/').status_code == 200

    # Test creating a game
    response = client.post('/create', data={
        'location': 'Test Park',
        'date': '2099-01-01',
        'time': '12:00',
        'level': 'Beginner',
        'max_players': '2'
    }, follow_redirects=True)

    assert b'Test Park' in response.data

    # Test searching
    assert b'Test Park' in client.get(
        '/games?search=Test'
    ).data

    # Test joining
    assert b'Alex' in client.post(
        '/join/1',
        data={'name': 'Alex'},
        follow_redirects=True
    ).data

    # Test leaving
    assert b'You left' in client.post(
        '/leave/1',
        follow_redirects=True
    ).data

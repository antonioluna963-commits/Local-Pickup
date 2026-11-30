# Local Pickup

Local Pickup is a web application that allows people
to organize and join local soccer games. Players can
create accounts, find games, select their positions,
and automatically generate soccer teams.

## Features

- Register and log into an account
- Create soccer games
- Search games by location
- Filter games by skill level
- Join and leave games
- View registered players
- Track player capacity
- View game status
- View directions using Google Maps
- View joined games
- Create and edit player profiles
- Select preferred playing positions
- Select player skill levels
- Save favorite soccer teams
- Support 5v5, 7v7, 9v9, and 11v11 games
- Support starting players and substitutes
- Automatically generate Blue and Red teams
- Balance teams using positions and skill levels
- Display players on a visual soccer field
- Regenerate teams

## Technologies

- Python
- Flask
- Flask-SQLAlchemy
- Flask-WTF
- HTML
- CSS
- JavaScript
- SQLite
- PostgreSQL
- Gunicorn
- Pytest
- GitHub Actions
- Render

## Run Locally

Create a virtual environment:

```bash
python3 -m venv .venv
```

Activate the virtual environment:

```bash
source .venv/bin/activate
```

Install the required libraries:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
python app.py
```

Open http://127.0.0.1:5002 in your browser.

If port 5002 is already in use, run:

```bash
python -m flask --app app run --port 5003
```

## Database

SQLite is used for local development.
PostgreSQL is supported for cloud deployment.

The database stores user accounts, player profiles,
soccer games, and player registrations.

## Security

- Password hashing
- CSRF protection
- Session-based authentication
- Form validation
- Account-based player removal
- Environment variables for production credentials

## Testing

Run the automated tests:

```bash
python -m pytest -v
```

The tests cover registration, login, player profiles,
game creation, position selection, team generation,
leaving games, and CSRF protection.

GitHub Actions is used for continuous integration.

## Deployment

The application supports Render and PostgreSQL.

Build command:

```bash
pip install -r requirements.txt
```

Production start command:

```bash
gunicorn app:app
```

Required production environment variables:

- DATABASE_URL
- SECRET_KEY

## Limitations

- Existing databases may require manual schema updates.
- Local SQLite data is not automatically transferred.
- Player display names are public.
- Game times use the server clock.
- Team balancing is based on self-reported skill levels.
- Generated teams are not permanently saved.
- Team generation does not guarantee perfect balance.
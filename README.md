
# Pickup Soccer

Pickup Soccer is a web application that allows
people to organize and join local soccer games.

## Features

- Create soccer games
- Search games by location
- Filter games by skill level
- Join and leave games
- View registered players
- Track player capacity
- View game status

## Technologies

- Python
- Flask
- SQLAlchemy
- HTML
- CSS
- JavaScript
- SQLite
- PostgreSQL
- GitHub Actions

## Run Locally

Install the required libraries:

pip install -r requirements.txt

Run the application:

python app.py

Open http://127.0.0.1:5000 in your browser.

## Testing

python -m pytest

## Deployment

The application supports Render and PostgreSQL.
The production start command is gunicorn app:app.

## Limitations

Previous SQLite data is not automatically migrated.
Player names are public.
Leaving games depends on the browser session.
Game times use the server clock.

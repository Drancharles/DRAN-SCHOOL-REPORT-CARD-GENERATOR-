"""
Optional helper: run `python seed.py` locally to create the database and the
seeded admin account without starting the web server. The app also does this
automatically on first startup, so you usually don't need to run this by hand.
"""
from app import create_app

if __name__ == "__main__":
    create_app()
    print("Database initialized and admin account ensured.")

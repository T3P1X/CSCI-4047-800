import json
from pathlib import Path

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.database import Base, engine
from app.models import Game


games_data = json.loads(Path(__file__).with_name("games.json").read_text(encoding="utf-8"))
original_titles = {
    "Grand Theft Auto III",
    "Grand Theft Auto: Vice City",
    "Grand Theft Auto: San Andreas",
}


def populate():
    """Install the expanded catalog once, preserving edits and deletions."""
    with engine.connect() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        had_games = inspect(connection).has_table(Game.__tablename__)
        Base.metadata.create_all(connection)
        connection.exec_driver_sql(
            "CREATE TABLE IF NOT EXISTS catalog_updates (name TEXT PRIMARY KEY)"
        )
        update = "franchise-through-vi"
        applied = connection.exec_driver_sql(
            "SELECT 1 FROM catalog_updates WHERE name = ?", (update,)
        ).first()
        if applied is None:
            with Session(bind=connection) as session:
                titles = {name.casefold() for name in session.scalars(select(Game.title))}
                for game in games_data:
                    title = game["title"]
                    if had_games and title in original_titles:
                        continue
                    if title.casefold() not in titles:
                        session.add(Game(**game))
                session.flush()
            connection.exec_driver_sql("INSERT INTO catalog_updates VALUES (?)", (update,))
        connection.commit()

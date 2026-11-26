from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Game
from app.schemas import GameCreate, GameResponse, GameUpdate

router = APIRouter(prefix="/games", tags=["games"])

NOT_FOUND_DETAIL = "Game not found"
CONFLICT_DETAIL = "An game with that title and setting already exists"

# These only add the errors to the /docs page. They don't raise anything.
NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": NOT_FOUND_DETAIL}}
CONFLICT: dict[int | str, dict[str, Any]] = {409: {"description": CONFLICT_DETAIL}}


def get_game_or_404(game_id: int, db: Session) -> Game:
    game = db.query(Game).filter(Game.id == game_id).first()
    if game is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND_DETAIL
        )
    return game


def check_for_duplicate(
    title: str, setting: str, db: Session, ignore_id: int | None = None
) -> None:
    """Raise a 409 if another game already has this title and setting (ignoring case)."""
    query = db.query(Game).filter(
        func.lower(Game.title) == title.lower(),
        func.lower(Game.setting) == setting.lower(),
    )
    if ignore_id is not None:
        query = query.filter(Game.id != ignore_id)
    if query.first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=CONFLICT_DETAIL
        )


@router.get("/", response_model=list[GameResponse])
def read_games(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(
        10, ge=0, le=100, description="Maximum number of records to return (0-100)"
    ),
    setting: str | None = Query(
        None,
        description="Only return games whose setting contains this text (not case-sensitive)",
    ),
    db: Session = Depends(get_db),
):
    """
    Return a list of games, ordered by ID.

    - **skip**: number of records to skip (for pagination)
    - **limit**: maximum number of records to return (default 10, max 100)
    - **setting**: optional filter, e.g. `?setting=liberty`
    """
    query = db.query(Game)
    if setting:
        query = query.filter(Game.setting.ilike(f"%{setting}%"))
    return query.order_by(Game.id).offset(skip).limit(limit).all()


@router.get("/{game_id}", response_model=GameResponse, responses=NOT_FOUND)
def read_game(game_id: int, db: Session = Depends(get_db)):
    """Return one game by its ID. Returns 404 if no game has that ID."""
    return get_game_or_404(game_id, db)


@router.post(
    "/",
    response_model=GameResponse,
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT,
)
def create_game(game: GameCreate, db: Session = Depends(get_db)):
    """
    Create a new game and return it with its new ID.

    Returns 409 if an game with the same title and setting already exists
    (not case-sensitive).
    """
    check_for_duplicate(game.title, game.setting, db)
    db_game = Game(**game.model_dump())
    db.add(db_game)
    db.commit()
    db.refresh(db_game)
    return db_game


@router.put(
    "/{game_id}", response_model=GameResponse, responses={**NOT_FOUND, **CONFLICT}
)
def update_game(
    game_id: int, game: GameUpdate, db: Session = Depends(get_db)
):
    """
    Replace every field of an existing game.

    Returns 404 if no game has that ID, and 409 if the new title and setting
    match a *different* game.
    """
    db_game = get_game_or_404(game_id, db)
    check_for_duplicate(game.title, game.setting, db, ignore_id=game_id)
    for field, value in game.model_dump().items():
        setattr(db_game, field, value)
    db.commit()
    db.refresh(db_game)
    return db_game


@router.delete(
    "/{game_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND
)
def delete_game(game_id: int, db: Session = Depends(get_db)):
    """Delete an game. Returns 204 with no body, or 404 if no game has that ID."""
    db_game = get_game_or_404(game_id, db)
    db.delete(db_game)
    db.commit()

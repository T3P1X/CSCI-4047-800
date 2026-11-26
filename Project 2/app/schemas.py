from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GameBase(BaseModel):
    title: str = Field(min_length=1, description="Game title")
    setting: str = Field(min_length=1, description="The city or region where the game is set")
    year: int = Field(ge=1997, description="Original release year")
    developer: str = Field(min_length=1, description='Development studio')
    platforms: str = Field(min_length=1, description="Platforms included in this catalog entry")
    description: str = Field(min_length=1, description="Short summary of the game")

    @field_validator("year")
    @classmethod
    def year_not_in_future(cls, value: int) -> int:
        if value > date.today().year:
            raise ValueError("year cannot be in the future")
        return value


class GameCreate(GameBase):
    """Body of a POST request. No `id`: the database assigns it."""


class GameUpdate(GameBase):
    """Body of a PUT request. An update replaces every field."""


class GameResponse(GameBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

from sqlalchemy import Column, Integer, String

from app.database import Base


class Game(Base):
    __tablename__ = "games"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    setting = Column(String, index=True)
    year = Column(Integer)
    developer = Column(String)
    platforms = Column(String)
    description = Column(String)

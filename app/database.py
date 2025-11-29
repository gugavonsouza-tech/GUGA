# app/database.py
from sqlmodel import SQLModel, create_engine
from app.config import settings

engine = create_engine(settings.DATABASE_URL, echo=False)

def create_db():
    SQLModel.metadata.create_all(engine)

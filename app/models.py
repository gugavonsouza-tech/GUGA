from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field, create_engine, Session, Relationship, select

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    email: Optional[str] = Field(default=None, index=True)
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    devices: list["Device"] = Relationship(back_populates="user", sa_relationship_kwargs={"cascade":"all,delete"})
    follows: list["UserFollow"] = Relationship(back_populates="user", sa_relationship_kwargs={"cascade":"all,delete"})

class Device(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    fcm_token: str = Field(index=True)
    platform: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="devices")

class FollowedManga(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    mangadex_id: str = Field(index=True)  # uuid from MangaDex
    title: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    followers: list["UserFollow"] = Relationship(back_populates="manga")

class UserFollow(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    manga_id: int = Field(foreign_key="followedmanga.id")
    added_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="follows")
    manga: Optional[FollowedManga] = Relationship(back_populates="followers")

class SeenChapter(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    chapter_id: str = Field(index=True)  # MangaDex chapter id
    mangadex_id: str = Field(index=True)
    chapter_number: Optional[str] = None
    title: Optional[str] = None
    detected_at: datetime = Field(default_factory=datetime.utcnow)

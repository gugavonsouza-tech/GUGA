import os
import asyncio
import logging
from datetime import timedelta
from typing import List

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlmodel import Session, select, SQLModel, create_engine

# Imports internos sempre relativos ao pacote "app"
from app.config import settings
from app.models import User, Device, FollowedManga, UserFollow, SeenChapter
from app.auth_utils import ALGORITHM
from app.auth_utils import get_password_hash
from app.auth_utils import verify_password
from app.auth_utils import create_access_token
from app.auth_utils import SECRET_KEY as AUTH_SECRET


from app.schemas import Token, UserCreate, UserOut, FollowIn, DeviceIn
from app.mangadex_client import get_manga_feed, parse_chapters_from_feed
from app.firebase_client import send_push_to_tokens, init_firebase_from_base64_env


# =========================
# CONFIG
# =========================
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./dev.db")
POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "300"))
TRANSLATED_LANG = os.getenv("MANGADEX_LANG", "en")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

engine = create_engine(DATABASE_URL, echo=False)


# =========================
# DB INIT
# =========================
def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


create_db_and_tables()


# =========================
# FASTAPI APP
# =========================
app = FastAPI(title="MangaWatcher Multiuser Backend")


# =========================
# SESSION DEPENDENCY
# =========================
def get_session():
    with Session(engine) as session:
        yield session


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


# =========================
# AUTH HELPERS
# =========================
def get_current_user(token: str = Depends(oauth2_scheme), session: Session = Depends(get_session)) -> User:
    try:
        payload = jwt.decode(token, AUTH_SECRET, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid auth token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = session.exec(select(User).where(User.id == int(user_id))).first()

    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


# =========================
# AUTH ROUTES
# =========================
@app.post("/auth/signup", response_model=UserOut)
def signup(data: UserCreate, session: Session = Depends(get_session)):
    if session.exec(select(User).where(User.username == data.username)).first():
        raise HTTPException(status_code=400, detail="username already taken")

    user = User(
        username=data.username,
        email=data.email,
        hashed_password=get_password_hash(data.password),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@app.post("/auth/token", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.username == form_data.username)).first()

    if not user:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    if not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    access_token = create_access_token(
        data={"sub": str(user.id)},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    return Token(access_token=access_token)


# =========================
# DEVICE ROUTES
# =========================
@app.post("/devices")
def register_device(
    d: DeviceIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    existing = session.exec(select(Device).where(Device.fcm_token == d.fcm_token)).first()

    if existing:
        return {"ok": True, "device_id": existing.id}

    dev = Device(user_id=user.id, fcm_token=d.fcm_token, platform=d.platform)
    session.add(dev)
    session.commit()
    session.refresh(dev)
    return {"ok": True, "device_id": dev.id}


@app.delete("/devices")
def unregister_device(
    d: DeviceIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    existing = session.exec(
        select(Device).where(Device.fcm_token == d.fcm_token, Device.user_id == user.id)
    ).first()

    if not existing:
        raise HTTPException(status_code=404, detail="Device not found")

    session.delete(existing)
    session.commit()
    return {"ok": True}


# =========================
# FOLLOW ROUTES
# =========================
@app.post("/follow")
def follow_manga(
    f: FollowIn,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    fm = session.exec(
        select(FollowedManga).where(FollowedManga.mangadex_id == f.mangadex_id)
    ).first()

    if not fm:
        fm = FollowedManga(mangadex_id=f.mangadex_id, title=f.title)
        session.add(fm)
        session.commit()
        session.refresh(fm)

    if session.exec(
        select(UserFollow).where(UserFollow.user_id == user.id, UserFollow.manga_id == fm.id)
    ).first():
        return {"ok": True, "message": "already following"}

    uf = UserFollow(user_id=user.id, manga_id=fm.id)
    session.add(uf)
    session.commit()
    return {"ok": True}


@app.delete("/follow/{mangadex_id}")
def unfollow_manga(
    mangadex_id: str,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    fm = session.exec(
        select(FollowedManga).where(FollowedManga.mangadex_id == mangadex_id)
    ).first()

    if not fm:
        raise HTTPException(status_code=404, detail="manga not found")

    uf = session.exec(
        select(UserFollow).where(UserFollow.user_id == user.id, UserFollow.manga_id == fm.id)
    ).first()

    if not uf:
        raise HTTPException(status_code=404, detail="not following")

    session.delete(uf)
    session.commit()
    return {"ok": True}


@app.get("/follows")
def list_user_follows(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    follows = session.exec(select(UserFollow).where(UserFollow.user_id == user.id)).all()
    return [
        {"mangadex_id": uf.manga.mangadex_id, "title": uf.manga.title}
        for uf in follows
    ]


# =========================
# CHAPTER HISTORY
# =========================
@app.get("/chapters/recent")
def recent_chapters(limit: int = 50, session: Session = Depends(get_session)):
    return session.exec(
        select(SeenChapter).order_by(SeenChapter.detected_at.desc()).limit(limit)
    ).all()


# =========================
# NOTIFICATIONS
# =========================
async def notify_followers_of_new_chapter(mangadex_id: str, chapter: dict):
    with Session(engine) as session:
        fm = session.exec(
            select(FollowedManga).where(FollowedManga.mangadex_id == mangadex_id)
        ).first()

        if not fm:
            return

        followers = session.exec(
            select(UserFollow).where(UserFollow.manga_id == fm.id)
        ).all()

        tokens = []
        for uf in followers:
            devices = session.exec(select(Device).where(Device.user_id == uf.user_id)).all()
            tokens.extend([d.fcm_token for d in devices])

        if not tokens:
            return

        title = fm.title or "Novo capitulo"
        body = f"Capítulo {chapter.get('chapter')} {chapter.get('title') or ''}"
        send_push_to_tokens(tokens, title, body, data_payload=chapter)


# =========================
# BACKGROUND LOOP
# =========================
async def poll_loop():
    logging.info("Starting poll loop")

    try:
        init_firebase_from_base64_env()
    except Exception as e:
        logging.warning(f"Firebase init failed: {e}")

    while True:
        try:
            with Session(engine) as session:
                mangas = session.exec(select(FollowedManga)).all()

                for m in mangas:
                    try:
                        feed = await get_manga_feed(m.mangadex_id, translated_language=TRANSLATED_LANG)
                        chapters = parse_chapters_from_feed(feed)

                        for ch in chapters:
                            if session.exec(
                                select(SeenChapter).where(SeenChapter.chapter_id == ch["chapter_id"])
                            ).first():
                                continue

                            seen = SeenChapter(
                                chapter_id=ch["chapter_id"],
                                mangadex_id=m.mangadex_id,
                                chapter_number=ch.get("chapter"),
                                title=ch.get("title"),
                            )
                            session.add(seen)
                            session.commit()

                            asyncio.create_task(
                                notify_followers_of_new_chapter(m.mangadex_id, ch)
                            )

                    except Exception as ex:
                        logging.exception(f"Error checking manga {m.mangadex_id}: {ex}")

        except Exception:
            logging.exception("Error in outer poll loop")

        await asyncio.sleep(POLL_INTERVAL_SECONDS)


@app.on_event("startup")
async def startup_event():
    asyncio.create_task(poll_loop())


@app.get("/health")
def health():
    return {"status": "ok"}

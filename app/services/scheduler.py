# app/services/scheduler.py
from apscheduler.schedulers.background import BackgroundScheduler
from app.services.mangadex import get_latest_chapter
from app.services.notifier import send_notification
from app.database import engine
from sqlmodel import Session, select
from app.models import Follow, User

scheduler = BackgroundScheduler()

def check_updates():
    with Session(engine) as session:
        follows = session.exec(select(Follow)).all()

        for follow in follows:
            chapter = asyncio.run(get_latest_chapter(follow.manga_id))
            if chapter:
                users = session.exec(
                    select(User).where(User.id == follow.user_id)
                ).all()
                for user in users:
                    if user.fcm_token:
                        send_notification(
                            token=user.fcm_token,
                            title=f"Novo capítulo de {follow.manga_title}",
                            body=f"Capítulo novo disponível!"
                        )

def start_scheduler():
    scheduler.add_job(check_updates, "interval", minutes=15)
    scheduler.start()

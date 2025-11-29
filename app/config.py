# config.py
from dotenv import load_dotenv
import os

load_dotenv()  # carrega o .env

class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "default-key")
    FCM_PROJECT_ID: str = os.getenv("FCM_PROJECT_ID")
    FCM_PRIVATE_KEY: str = os.getenv("FCM_PRIVATE_KEY")
    FCM_CLIENT_EMAIL: str = os.getenv("FCM_CLIENT_EMAIL")

settings = Settings()


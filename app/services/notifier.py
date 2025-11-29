# app/services/notifier.py
import firebase_admin
from firebase_admin import credentials, messaging
from app.config import settings

# Cria credenciais Firebase a partir das variáveis de ambiente
cred_data = {
    "type": "service_account",
    "project_id": settings.FCM_PROJECT_ID,
    "private_key_id": "not-required",
    "private_key": settings.FCM_PRIVATE_KEY.replace("\\n", "\n"),
    "client_email": settings.FCM_CLIENT_EMAIL,
    "client_id": "not-needed",
    "token_uri": "https://oauth2.googleapis.com/token"
}

cred = credentials.Certificate(cred_data)
firebase_admin.initialize_app(cred)

def send_notification(token: str, title: str, body: str):
    message = messaging.Message(
        notification=messaging.Notification(
            title=title,
            body=body
        ),
        token=token
    )
    messaging.send(message)

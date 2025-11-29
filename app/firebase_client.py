import os
import base64
import json
import firebase_admin
from firebase_admin import messaging, credentials

_initialized = False

def init_firebase_from_base64_env():
    global _initialized
    if _initialized:
        return
    b64 = os.getenv("FIREBASE_SERVICE_ACCOUNT_BASE64")
    if not b64:
        raise RuntimeError("FIREBASE_SERVICE_ACCOUNT_BASE64 not set")
    data = base64.b64decode(b64)
    sa = json.loads(data)
    cred = credentials.Certificate(sa)
    firebase_admin.initialize_app(cred)
    _initialized = True

def send_push_to_tokens(tokens: list[str], title: str, body: str, data_payload: dict | None = None):
    init_firebase_from_base64_env()
    message = messaging.MulticastMessage(
        notification=messaging.Notification(title=title, body=body),
        data=data_payload or {},
        tokens=tokens
    )
    response = messaging.send_multicast(message)
    return response

import secrets

import requests
from django.conf import settings
from django.contrib.auth.hashers import make_password

from .models import SignupRequest


def call(method, **data):
    url = f'https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/{method}'
    return requests.post(url, json=data, timeout=40).json()


def handle(update, send=None):
    send = send or (lambda chat_id, text, **kw: call('sendMessage', chat_id=chat_id, text=text, **kw))
    message = update.get('message')
    if not message:
        return
    chat_id = message['chat']['id']
    text = (message.get('text') or '').strip()
    if not text.startswith('/start'):
        return
    parts = text.split(maxsplit=1)
    req = SignupRequest.objects.filter(token=parts[1]).first() if len(parts) > 1 else None
    if not req or req.expired():
        send(chat_id, "Salom! Avval saytda ro'yxatdan o'tishni boshlang, so'ng u yerdagi tugmani bosing.")
        return
    code = f'{secrets.randbelow(10000):04d}'
    req.chat_id = chat_id
    req.code_hash = make_password(code)
    req.save(update_fields=['chat_id', 'code_hash'])
    send(chat_id, f'Salom, {req.name}!\nTasdiqlash kodi: {code}\nKod 10 daqiqa amal qiladi. Uni saytga kiriting.')
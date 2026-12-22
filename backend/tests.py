import re
import secrets

import requests
from django.conf import settings
from django.contrib.auth.hashers import make_password

from .models import SignupRequest


def call(method, **data):
    url = f'https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/{method}'
    return requests.post(url, json=data, timeout=40).json()


def digits_phone(value):
    return '+' + re.sub(r'\D', '', value or '')


def handle(update, send=None):
    """Telegramdan kelgan bitta xabarni qayta ishlaydi."""
    send = send or (lambda chat_id, text, **kw: call('sendMessage', chat_id=chat_id, text=text, **kw))
    message = update.get('message')
    if not message:
        return
    chat_id = message['chat']['id']
    sender = message.get('from', {}).get('id')

    contact = message.get('contact')
    if contact:
        if contact.get('user_id') != sender:
            send(chat_id, "Iltimos, faqat o'zingizning raqamingizni tugma orqali yuboring.")
            return
        req = SignupRequest.objects.filter(chat_id=chat_id).order_by('-created').first()
        if not req or req.expired():
            send(chat_id, "So'rov topilmadi yoki eskirgan. Saytdan qaytadan boshlang.")
            return
        if digits_phone(contact.get('phone_number')) != req.phone:
            send(chat_id, f"Bu raqam saytda kiritilgan raqamga mos emas. Saytda {req.phone} yozilgan.")
            return
        code = f'{secrets.randbelow(10000):04d}'
        req.code_hash = make_password(code)
        req.save(update_fields=['code_hash'])
        send(chat_id, f'Tasdiqlash kodi: {code}\nKod 10 daqiqa amal qiladi. Uni saytga kiriting.',
             reply_markup={'remove_keyboard': True})
        return

    text = (message.get('text') or '').strip()
    if text.startswith('/start'):
        parts = text.split(maxsplit=1)
        req = SignupRequest.objects.filter(token=parts[1]).first() if len(parts) > 1 else None
        if not req or req.expired():
            send(chat_id, "Salom! Avval saytda ro'yxatdan o'tishni boshlang, so'ng u yerdagi tugmani bosing.")
            return
        req.chat_id = chat_id
        req.save(update_fields=['chat_id'])
        send(chat_id, f'Salom, {req.name}! Kod olish uchun pastdagi tugma orqali telefon raqamingizni yuboring.',
             reply_markup={'keyboard': [[{'text': 'Raqamni yuborish', 'request_contact': True}]],
                           'resize_keyboard': True, 'one_time_keyboard': True})

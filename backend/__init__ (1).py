from unittest import mock

from django.test import override_settings
from rest_framework.test import APITestCase

from . import telegram
from .models import SignupRequest

CONTACT = lambda phone, uid=7: {'message': {'chat': {'id': uid}, 'from': {'id': uid}, 'contact': {'phone_number': phone, 'user_id': uid}}}


@override_settings(TELEGRAM_BOT_USERNAME='test_bot', REST_FRAMEWORK={
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework.authentication.TokenAuthentication'],
    'DEFAULT_THROTTLE_RATES': {'auth': '1000/hour', 'verify': '1000/hour'}})
class TelegramSignupTests(APITestCase):
    form = {'name': 'Ali', 'phone': '+998 90 111 22 33', 'password': 'Kuchli-parol-77'}

    def start(self, form=None):
        r = self.client.post('/api/register/', form or self.form)
        self.assertEqual(r.status_code, 201, r.data)
        self.assertIn('t.me/test_bot?start=', r.data['bot_link'])
        return r.data['token']

    def bot(self, update):
        sent = []
        telegram.handle(update, send=lambda chat, text, **kw: sent.append(text))
        return sent

    def get_code(self, token, uid=7, phone='998901112233'):
        self.bot({'message': {'chat': {'id': uid}, 'from': {'id': uid}, 'text': '/start ' + token}})
        sent = self.bot(CONTACT(phone, uid))
        return sent[0].split()[2]

    def test_full_flow(self):
        token = self.start()
        from django.contrib.auth.models import User
        self.assertFalse(User.objects.exists())  # kod kiritilmaguncha akkaunt yo'q
        code = self.get_code(token)
        self.assertEqual(len(code), 4)
        r = self.client.post('/api/verify/', {'token': token, 'code': code})
        self.assertEqual(r.status_code, 201, r.data)
        self.assertTrue(r.data['token'])
        u = User.objects.get()
        self.assertEqual((u.username, u.first_name), ('+998901112233', 'Ali'))
        r = self.client.post('/api/login/', {'phone': '+998901112233', 'password': 'Kuchli-parol-77'})
        self.assertEqual(r.status_code, 200)

    def test_wrong_code_and_lockout(self):
        token = self.start()
        code = self.get_code(token)
        bad = '0000' if code != '0000' else '1111'
        for i in range(4):
            self.assertEqual(self.client.post('/api/verify/', {'token': token, 'code': bad}).status_code, 400)
        self.assertEqual(self.client.post('/api/verify/', {'token': token, 'code': bad}).status_code, 400)
        self.assertFalse(SignupRequest.objects.exists())  # 5 xatodan keyin so'rov o'chadi
        self.assertEqual(self.client.post('/api/verify/', {'token': token, 'code': code}).status_code, 400)

    def test_code_needed_first(self):
        token = self.start()
        self.assertEqual(self.client.post('/api/verify/', {'token': token, 'code': '1234'}).status_code, 400)

    def test_other_phone_rejected(self):
        token = self.start()
        self.bot({'message': {'chat': {'id': 9}, 'from': {'id': 9}, 'text': '/start ' + token}})
        sent = self.bot(CONTACT('998909999999', 9))
        self.assertIn('mos emas', sent[0])
        self.assertEqual(SignupRequest.objects.get().code_hash, '')

    def test_forwarded_contact_rejected(self):
        token = self.start()
        self.bot({'message': {'chat': {'id': 9}, 'from': {'id': 9}, 'text': '/start ' + token}})
        upd = CONTACT('998901112233', 9)
        upd['message']['contact']['user_id'] = 12345  # boshqa odamning kontakti
        self.assertIn("o'zingizning", self.bot(upd)[0])
        self.assertEqual(SignupRequest.objects.get().code_hash, '')

    def test_expired(self):
        token = self.start()
        code = self.get_code(token)
        from datetime import timedelta
        from django.utils import timezone
        SignupRequest.objects.update(created=timezone.now() - timedelta(minutes=11))
        self.assertEqual(self.client.post('/api/verify/', {'token': token, 'code': code}).status_code, 400)

    def test_existing_phone_blocked(self):
        token = self.start()
        self.client.post('/api/verify/', {'token': token, 'code': self.get_code(token)})
        self.assertEqual(self.client.post('/api/register/', self.form).status_code, 400)

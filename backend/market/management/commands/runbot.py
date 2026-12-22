import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from market import telegram


class Command(BaseCommand):
    help = 'Telegram botni ishga tushiradi'

    def handle(self, *args, **options):
        if not settings.TELEGRAM_BOT_TOKEN:
            raise CommandError('.env faylida TELEGRAM_BOT_TOKEN topilmadi.')
        me = telegram.call('getMe')
        if not me.get('ok'):
            raise CommandError("Token noto'g'ri: " + str(me.get('description')))
        telegram.call('deleteWebhook')
        self.stdout.write(self.style.SUCCESS(f"Bot ishga tushdi: @{me['result']['username']}  (to'xtatish: Ctrl+C)"))
        offset = None
        while True:
            try:
                data = telegram.call('getUpdates', offset=offset, timeout=30)
                for update in data.get('result', []):
                    offset = update['update_id'] + 1
                    try:
                        telegram.handle(update)
                    except Exception as e:
                        self.stderr.write(f'Xato: {e}')
            except KeyboardInterrupt:
                break
            except Exception as e:
                self.stderr.write(f'Aloqa xatosi: {e}')
                time.sleep(3)
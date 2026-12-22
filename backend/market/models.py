from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Listing(models.Model):
    KINDS = [('texnika', 'Texnika'), ('usta', 'Usta')]
    UNITS = [('kun', 'Kunlik'), ('soat', 'Soatlik')]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='listings')
    kind = models.CharField(max_length=10, choices=KINDS)
    type = models.CharField(max_length=50)
    title = models.CharField(max_length=120)
    price = models.PositiveBigIntegerField(validators=[MinValueValidator(1)])
    unit = models.CharField(max_length=5, choices=UNITS, default='kun')
    region = models.CharField(max_length=40)
    district = models.CharField(max_length=60)
    phone = models.CharField(max_length=13)
    delivery = models.BooleanField(default=False)
    operator = models.BooleanField(default=False)
    text = models.TextField(blank=True, max_length=2000)
    image = models.ImageField(upload_to='listings/', blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return self.title


class SignupRequest(models.Model):
    token = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=60)
    phone = models.CharField(max_length=13)
    password_hash = models.CharField(max_length=128)
    chat_id = models.BigIntegerField(null=True, blank=True)
    code_hash = models.CharField(max_length=128, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    created = models.DateTimeField(auto_now_add=True)

    def expired(self):
        from datetime import timedelta
        from django.utils import timezone
        return timezone.now() - self.created > timedelta(minutes=10)

    def __str__(self):
        return self.phone
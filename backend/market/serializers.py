import re

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Listing


def clean_phone(value):
    digits = re.sub(r'\D', '', value)
    if len(digits) == 9:
        digits = '998' + digits
    if not re.fullmatch(r'998\d{9}', digits):
        raise serializers.ValidationError("Telefon raqami +998 XX XXX XX XX ko'rinishida bo'lsin.")
    return '+' + digits


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=60)
    phone = serializers.CharField(max_length=25)
    password = serializers.CharField(write_only=True)

    def validate_phone(self, value):
        phone = clean_phone(value)
        if User.objects.filter(username=phone).exists():
            raise serializers.ValidationError("Bu raqam bilan akkaunt bor. Kirish bo'limidan kiring.")
        return phone

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, data):
        return User.objects.create_user(username=data['phone'], password=data['password'], first_name=data['name'])


class ListingSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(max_length=25)
    mine = serializers.SerializerMethodField()

    class Meta:
        model = Listing
        exclude = ['owner']

    def get_mine(self, obj):
        request = self.context.get('request')
        return bool(request and obj.owner_id == request.user.id)

    def validate_phone(self, value):
        return clean_phone(value)

    def validate_image(self, value):
        if value and value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("Rasm 5 MB dan kichik bo'lsin.")
        return value
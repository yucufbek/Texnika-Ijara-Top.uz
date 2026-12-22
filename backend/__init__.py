import secrets

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User
from rest_framework import permissions, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .models import Listing, SignupRequest
from .serializers import ListingSerializer, RegisterSerializer, clean_phone


class AuthThrottle(AnonRateThrottle):
    scope = 'auth'


def session(user):
    token, _ = Token.objects.get_or_create(user=user)
    return {'token': token.key, 'user': {'name': user.first_name, 'phone': user.username}}


class VerifyThrottle(AnonRateThrottle):
    scope = 'verify'


@api_view(['POST'])
@throttle_classes([AuthThrottle])
def register(request):
    """1-qadam: ma'lumotni tekshiradi, Telegram havolasini beradi. Akkaunt hali ochilmaydi."""
    if not settings.TELEGRAM_BOT_USERNAME:
        return Response({'detail': 'Telegram bot sozlanmagan (.env faylini tekshiring).'}, status=503)
    s = RegisterSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    SignupRequest.objects.filter(phone=d['phone']).delete()
    req = SignupRequest.objects.create(token=secrets.token_urlsafe(18), name=d['name'], phone=d['phone'],
                                       password_hash=make_password(d['password']))
    return Response({'token': req.token, 'phone': req.phone,
                     'bot_link': f'https://t.me/{settings.TELEGRAM_BOT_USERNAME}?start={req.token}'}, status=201)


@api_view(['POST'])
@throttle_classes([VerifyThrottle])
def verify(request):
    """2-qadam: 4 xonali kod to'g'ri bo'lsa akkaunt ochiladi."""
    req = SignupRequest.objects.filter(token=str(request.data.get('token', ''))).first()
    if not req or req.expired():
        if req:
            req.delete()
        return Response({'detail': "Vaqt tugadi. Qaytadan ro'yxatdan o'ting."}, status=400)
    if not req.code_hash:
        return Response({'detail': 'Avval Telegram botdan kod oling.'}, status=400)
    if not check_password(str(request.data.get('code', '')).strip(), req.code_hash):
        req.attempts += 1
        if req.attempts >= 5:
            req.delete()
            return Response({'detail': "Juda ko'p xato. Qaytadan ro'yxatdan o'ting."}, status=400)
        req.save(update_fields=['attempts'])
        return Response({'detail': f"Kod noto'g'ri. Yana {5 - req.attempts} ta urinish bor."}, status=400)
    if User.objects.filter(username=req.phone).exists():
        req.delete()
        return Response({'detail': "Bu raqam bilan akkaunt bor. Kirish bo'limidan kiring."}, status=400)
    user = User(username=req.phone, first_name=req.name, password=req.password_hash)
    user.save()
    req.delete()
    return Response(session(user), status=201)


@api_view(['POST'])
@throttle_classes([AuthThrottle])
def login(request):
    phone = clean_phone(str(request.data.get('phone', '')))
    user = authenticate(username=phone, password=request.data.get('password'))
    if not user:
        return Response({'detail': "Telefon raqami yoki parol noto'g'ri."}, status=400)
    return Response(session(user))


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def logout(request):
    request.auth.delete()
    return Response(status=204)


class IsOwnerOrReadOnly(permissions.IsAuthenticatedOrReadOnly):
    def has_object_permission(self, request, view, obj):
        return request.method in permissions.SAFE_METHODS or obj.owner == request.user


class ListingViewSet(viewsets.ModelViewSet):
    queryset = Listing.objects.all()
    serializer_class = ListingSerializer
    permission_classes = [IsOwnerOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

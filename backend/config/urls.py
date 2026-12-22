from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from market import api

router = DefaultRouter()
router.register('listings', api.ListingViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/verify/', api.verify),
    path('api/register/', api.register),
    path('api/login/', api.login),
    path('api/logout/', api.logout),
    path('api/', include(router.urls)),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
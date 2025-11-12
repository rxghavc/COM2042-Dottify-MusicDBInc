# Write your URL patterns here.
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import AlbumViewSet

router = DefaultRouter()
router.register(r'albums', AlbumViewSet)

urlpatterns = [
    path('', include(router.urls)),
]

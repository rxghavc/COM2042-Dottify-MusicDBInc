# Write your URL patterns here.
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_nested.routers import NestedSimpleRouter
from .api_views import AlbumViewSet, SongViewSet, PlaylistViewSet, NestedSongViewSet, StatisticsAPIView

router = DefaultRouter()
router.register(r'albums', AlbumViewSet)
router.register(r'songs', SongViewSet)
router.register(r'playlists', PlaylistViewSet, basename='playlist')

nested_router = NestedSimpleRouter(router, r'albums', lookup='album')
nested_router.register(r'songs', NestedSongViewSet, basename='album-songs')

urlpatterns = [
    path('', include(router.urls)),
    path('', include(nested_router.urls)),
    path('statistics/', StatisticsAPIView.as_view(), name='statistics'),
]

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_nested.routers import NestedSimpleRouter

from .api_views import (
    AlbumViewSet,
    SongViewSet,
    PlaylistViewSet,
    NestedSongViewSet,
    StatisticsAPIView,
)
from . import views


router = DefaultRouter()
router.register(r'albums', AlbumViewSet)
router.register(r'songs', SongViewSet)
router.register(r'playlists', PlaylistViewSet, basename='playlist')

nested_router = NestedSimpleRouter(router, r'albums', lookup='album')
nested_router.register(
    r"songs",
    NestedSongViewSet,
    basename="album-songs"
)


urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),

    path('albums/search/', views.AlbumSearchView.as_view(), name='album-search'),
    path('albums/new/', views.AlbumCreateView.as_view(), name='album-create'),
    path('albums/<int:pk>/edit/', views.AlbumUpdateView.as_view(), name='album-edit'),
    path('albums/<int:pk>/delete/', views.AlbumDeleteView.as_view(), name='album-delete'),
    path('albums/<int:pk>/', views.AlbumDetailView.as_view(), name='album-detail'),
    path('albums/<int:pk>/<slug:slug>/', views.AlbumDetailView.as_view(), name='album-detail-slug'),

    path('songs/new/', views.SongCreateView.as_view(), name='song-create'),
    path('songs/<int:pk>/', views.SongDetailView.as_view(), name='song-detail'),
    path('songs/<int:pk>/edit/', views.SongUpdateView.as_view(), name='song-edit'),
    path('songs/<int:pk>/delete/', views.SongDeleteView.as_view(), name='song-delete'),

    path('users/<int:pk>/', views.UserDetailRedirectView.as_view(), name='user-detail-redirect'),
    path('users/<int:pk>/<slug:slug>/', views.UserDetailView.as_view(), name='user-detail'),
    
    path('api/statistics/', StatisticsAPIView.as_view(), name='statistics'),
    path('api/', include(router.urls)),
    path('api/', include(nested_router.urls)),
]

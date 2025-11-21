# Use this file for your API viewsets only
# E.g., from rest_framework import ...
from rest_framework import viewsets, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Avg

from .models import Album, Song, Playlist, DottifyUser
from .serializers import AlbumSerializer, SongSerializer, PlaylistSerializer


class AlbumViewSet(viewsets.ModelViewSet):
    queryset = Album.objects.all()
    serializer_class = AlbumSerializer

class SongViewSet(viewsets.ModelViewSet):
    queryset = Song.objects.all()     # position hidden automatically via serializer
    serializer_class = SongSerializer

class PlaylistViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PlaylistSerializer

    def get_queryset(self):
        return Playlist.objects.filter(visibility=2)

class NestedSongViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = SongSerializer

    def get_queryset(self):
        album_id = self.kwargs['album_pk']
        return Song.objects.filter(album_id=album_id)


# ---- Statistics API ----

class StatisticsAPIView(APIView):
    def get(self, request):
        data = {
            'user_count': DottifyUser.objects.count(),
            'album_count': Album.objects.count(),
            'playlist_count': Playlist.objects.filter(visibility=2).count(),
            'song_length_average': Song.objects.aggregate(avg=Avg('length'))['avg'] or 0
        }
        return Response(data)
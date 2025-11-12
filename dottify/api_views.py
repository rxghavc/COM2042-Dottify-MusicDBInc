# Use this file for your API viewsets only
# E.g., from rest_framework import ...
from rest_framework import viewsets
from .models import Album
from .serializers import AlbumSerializer

class AlbumViewSet(viewsets.ModelViewSet):
    queryset = Album.objects.all()
    serializer_class = AlbumSerializer
# Write your API serialisers here.
from rest_framework import serializers
from .models import Album, Song

class SongTitleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Song
        fields = ['title']

class AlbumSerializer(serializers.ModelSerializer):
    song_set = serializers.SerializerMethodField()

    class Meta:
        model = Album
        # We exclude artist_account from both read/write operations
        exclude = ['artist_account']

    def get_song_set(self, obj):
        return [song.title for song in obj.songs.all()]
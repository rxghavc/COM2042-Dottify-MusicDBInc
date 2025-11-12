# Write your API serialisers here.
from rest_framework import serializers
from .models import Album, Song

class SongTitleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Song
        fields = ['title']

class SongSerializer(serializers.ModelSerializer):
    album = serializers.PrimaryKeyRelatedField(queryset=Album.objects.all())
    class Meta:
        model = Song
        fields = ['id', 'title', 'length', 'album']

class AlbumSerializer(serializers.ModelSerializer):
    song_set = serializers.SerializerMethodField()

    class Meta:
        model = Album
        exclude = ['artist_account']

    def get_song_set(self, obj):
        return [song.title for song in obj.songs.all()]
# Write your API serialisers here.
from rest_framework import serializers
from .models import Album, Song, Playlist, DottifyUser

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

class PlaylistSerializer(serializers.ModelSerializer):
    owner = serializers.CharField(source='owner.display_name', read_only=True)
    songs = serializers.HyperlinkedRelatedField(
        many=True,
        read_only=True,
        view_name='song-detail'
    )

    class Meta:
        model = Playlist
        fields = ['id', 'name', 'created_at', 'songs', 'owner']
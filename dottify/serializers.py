from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError

from .models import Album, Song, Playlist

class SongTitleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Song
        fields = ["title"]


class SongSerializer(serializers.ModelSerializer):
    album = serializers.PrimaryKeyRelatedField(
        queryset=Album.objects.all()
    )

    class Meta:
        model = Song
        fields = ['id', 'title', 'length', 'album']

    def create(self, validated_data):
        song = Song(**validated_data)
        try:
            song.full_clean()
            song.save()
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.message_dict)
        return song


class AlbumSerializer(serializers.ModelSerializer):
    song_set = serializers.SerializerMethodField()

    class Meta:
        model = Album
        exclude = ['artist_account']

    def get_song_set(self, obj):
        return [song.title for song in obj.songs.all()]

    def create(self, validated_data):
        album = Album(**validated_data)
        try:
            album.full_clean()
            album.save()
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.message_dict)
        return album


class PlaylistSerializer(serializers.ModelSerializer):
    owner = serializers.CharField(
        source="owner.display_name",
        read_only=True
    )
    songs = serializers.HyperlinkedRelatedField(
        many=True,
        read_only=True,
        view_name='song-detail'
    )

    class Meta:
        model = Playlist
        fields = ['id', 'name', 'created_at', 'songs', 'owner']

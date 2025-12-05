from django import forms

from .models import Album, Song


class AlbumForm(forms.ModelForm):
    class Meta:
        model = Album
        fields = [
            "title",
            "artist_name",
            "format",
            "release_date",
            "retail_price",
            "cover_image",
        ]


class SongForm(forms.ModelForm):
    class Meta:
        model = Song
        fields = ['title', 'length', 'album']

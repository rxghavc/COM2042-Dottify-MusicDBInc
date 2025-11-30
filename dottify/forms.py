# Any form helpers should go in this file.
from django import forms
from .models import Album

class AlbumForm(forms.ModelForm):
    class Meta:
        model = Album
        fields = ['title', 'artist_name', 'format', 'release_date', 'retail_price', 'cover_image']

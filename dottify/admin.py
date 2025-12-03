from django.contrib import admin

# Register your models here.
from .models import Album, Song, Playlist, DottifyUser, Rating, Comment, PlaylistSong

admin.site.register(Album)
admin.site.register(Song)
admin.site.register(Playlist)
admin.site.register(DottifyUser)
admin.site.register(Rating)
admin.site.register(Comment)
admin.site.register(PlaylistSong)
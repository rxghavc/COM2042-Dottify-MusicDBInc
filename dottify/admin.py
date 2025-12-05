from django.contrib import admin

from .models import (
    Album,
    Comment,
    DottifyUser,
    Playlist,
    PlaylistSong,
    Rating,
    Song,
)

admin.site.register(Album)
admin.site.register(Song)
admin.site.register(Playlist)
admin.site.register(DottifyUser)
admin.site.register(Rating)
admin.site.register(Comment)
admin.site.register(PlaylistSong)
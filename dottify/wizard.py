from data_wizard import register

from .models import Album, Song, Playlist, Rating, Comment, PlaylistSong


register(Album)
register(Song)
register(Playlist)
register(Rating)
register(Comment)
register(PlaylistSong)

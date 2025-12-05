from datetime import date, timedelta, datetime
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Avg
from django.template.defaultfilters import slugify
from django.utils import timezone


class DottifyUser(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    display_name = models.CharField(max_length=800)

    def __str__(self):
        return self.display_name


class Album(models.Model):
    cover_image = models.ImageField(
        default="no_cover.jpg",
        blank=True,
        null=True
    )
    title = models.CharField(max_length=800)
    artist_name = models.CharField(max_length=800)
    artist_account = models.ForeignKey(
        "DottifyUser",
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    retail_price = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.00")),
            MaxValueValidator(Decimal("999.99"))
        ]
    )

    class AlbumFormat(models.TextChoices):
        SINGLE = 'SNGL', 'Single'
        REMASTER = 'RMST', 'Remaster'
        DELUXE = 'DLUX', 'Deluxe Edition'
        COMPILATION = 'COMP', 'Compilation'
        LIVE = 'LIVE', 'Live Recording'

    format = models.CharField(
        max_length=5,
        choices=AlbumFormat.choices,
        blank=True,
        null=True
    )
    release_date = models.DateField()
    slug = models.SlugField(null=True, blank=True, editable=False)

    def clean(self):
        if self.release_date:
            if isinstance(self.release_date, str):
                self.release_date = datetime.strptime(
                    self.release_date, "%Y-%m-%d"
                ).date()

            if self.release_date > date.today() + timedelta(days=180):
                raise ValidationError(
                    "Release date cannot be more than 6 months in the future."
                )

    def save(self, *args, **kwargs):
        self.slug = slugify(self.title)
        self.clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title}"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["title", "artist_name", "format"],
                name="unique_album_per_artist_and_format"
            )
        ]


class Song(models.Model):
    title = models.CharField(max_length=800)
    length = models.PositiveIntegerField()
    position = models.PositiveIntegerField(
        null=True,
        blank=True,
        editable=False
    )
    album = models.ForeignKey(
        "Album",
        on_delete=models.CASCADE,
        related_name="songs"
    )

    def clean(self):
        if self.length < 10:
            raise ValidationError(
                "Song length must be at least 10 seconds."
            )

    def save(self, *args, **kwargs):
        if not self.position:
            last_song = (
                Song.objects
                .filter(album=self.album)
                .order_by("-position")
                .first()
            )
            self.position = 1 if not last_song else last_song.position + 1
        else:
            if self.pk:
                old_position = Song.objects.get(pk=self.pk).position
                if self.position != old_position:
                    raise ValidationError(
                        "Position cannot be changed once set."
                    )

        self.clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.length}s)"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["title", "album"],
                name="unique_song_per_album"
            )
        ]
        ordering = ["position"]


class PlaylistSong(models.Model):
    playlist = models.ForeignKey('Playlist', on_delete=models.CASCADE)
    song = models.ForeignKey('Song', on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["playlist", "song"],
                name="unique_song_in_playlist"
            )
        ]
    
    def __str__(self):
        return f"Mapped {self.song.title} → {self.playlist.name}"


class Playlist(models.Model):
    class Visibility(models.IntegerChoices):
        HIDDEN = 0, 'Hidden'
        UNLISTED = 1, 'Unlisted'
        PUBLIC = 2, 'Public'

    name = models.CharField(max_length=800)
    created_at = models.DateTimeField(auto_now_add=True)
    visibility = models.IntegerField(
        choices=Visibility.choices,
        default=Visibility.HIDDEN
    )
    owner = models.ForeignKey('DottifyUser', on_delete=models.CASCADE)
    songs = models.ManyToManyField(
        "Song",
        through="PlaylistSong",
        related_name="playlists"
    )

    def __str__(self):
        return self.name


class Rating(models.Model):
    def validate_stars(value):
        if value < 0 or value > 5:
            raise ValidationError(
                f"{value} is out of range (must be between 0 and 5)."
            )
        if (value * 10) % 5 != 0:
            raise ValidationError(
                f"{value} is not a valid increment "
                "(must be in 0.5 steps)."
            )

    song = models.ForeignKey(
        "Song",
        related_name="ratings",
        on_delete=models.CASCADE
    )
    stars = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        validators=[
            MinValueValidator(0.0),
            MaxValueValidator(5.0),
            validate_stars
        ]
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Rating {self.stars} for {self.song.title}"

    @staticmethod
    def get_average_rating_all_time(song):
        return (
            song.ratings.aggregate(Avg("stars"))["stars__avg"]
            or 0
        )

    @staticmethod
    def get_average_rating_last_7_days(song):
        one_week_ago = timezone.now() - timedelta(days=7)
        recent_ratings = song.ratings.filter(
            created_at__gte=one_week_ago
        )
        return recent_ratings.aggregate(Avg('stars'))['stars__avg'] or 0


class Comment(models.Model):
    comment_text = models.CharField(max_length=800)
    album = models.ForeignKey(
        "Album",
        related_name="comments",
        on_delete=models.CASCADE
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return (
            f"Comment by {self.user.username} on "
            f"{self.album.title}"
        )

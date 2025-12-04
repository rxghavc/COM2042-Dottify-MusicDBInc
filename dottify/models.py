from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.template.defaultfilters import slugify
from django.core.exceptions import ValidationError
from datetime import date, timedelta, datetime
from decimal import Decimal
from django.utils import timezone
from django.db.models import Avg

# Create your models here.

class DottifyUser(models.Model):
    """
    DottifyUser has the following ORM characteristics:
    - A user, provided by Django, where we import the auth User model
        - The import is this from documentation: 'from django.contrib.auth.models import User'
    - We can then extend that user model for our custom user model
    - A required profile name, denoted as the variable 'display_name'
    - We don't need to hassle with other permissions right now as Nick will add them later.
    - Disclaimer: NO REGISTRATION PAGE is required, Django admin panel will automatically handle that for us
        - We will need to specify the admin url in the urlpatterns arr in urls.py later.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    display_name = models.CharField(max_length=800)

class Album(models.Model):
    """
    Album has the following ORM characteristics:
    - A title (required), which MUST BE UNIQUE to the artist_name variable and the album format.
    - An artist name, denoted by var artist_name, which is a STRING and REQUIRED
    - An artist account, denoted by var artist_account, which is a DotiffyUser
    - A retail price, denoted by var retail_price, which is REQUIRED
        - Constraint: retail_price >= 0 && retail_price <= 999.99
    - A format (optional), which can be one of the following:
        - SNGL, Single
        - RMST, Remaster
        - DLUX, Deluxe Edition
        - COMP, Compilation
        - LIVE, Live Recording
    - A release date, denoted by release_date, for the album
        - Constraints: release_date <= 180 where 180 is 6 months (averaged 30 days)
    - A slug, NOT PROVIDED BY THE USER, which is updated and computed automatically using the album's title
        - Album slugs don't have to be unique
        - Slug field can be null/blank on instantiation but must be set when user saves the object.
    """
    cover_image = models.ImageField(default='no_cover.jpg', blank=True, null=True)
    title = models.CharField(max_length=800)
    artist_name = models.CharField(max_length=800)
    artist_account = models.ForeignKey('DottifyUser', on_delete=models.SET_NULL, null=True, blank=True)
    retail_price = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00')), MaxValueValidator(Decimal('999.99'))]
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
                self.release_date = datetime.strptime(self.release_date, '%Y-%m-%d').date()

            if self.release_date > date.today() + timedelta(days=180):
                raise ValidationError("Release date cannot be more than 6 months in the future.")

    def save(self, *args, **kwargs):
        self.slug = slugify(self.title)
        self.clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title}"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['title', 'artist_name', 'format'],
                name='unique_album_per_artist_and_format'
            )
        ]

class Song(models.Model):
    """
    Song has the following ORM characteristics:
    - A title (required), which MUST BE UNIQUE in an album (CharField)
    - Running time, denoted as the variable 'length', which is in number of seconds. (IntegerField)
        - Constraint: length >= 10
    - A position, in their album, which indicates the position in the tracklist for a given album
        - ORDER_BY position
        - The position_id is assigned automatically and CANNOT be changed.
        - We assume songs cannot be removed from albums once added.
        - Position may be blank/null but MUST BE SET when object is saved. (Essentially position cannot be null??)
    - An album field, for their parent album.
    """
    title = models.CharField(max_length=800)
    length = models.PositiveIntegerField()
    position = models.PositiveIntegerField(null=True, blank=True, editable=False)
    album = models.ForeignKey('Album', on_delete=models.CASCADE, related_name='songs')

    def clean(self):
        if self.length < 10:
            raise ValidationError("Song length must be at least 10 seconds.")

    def save(self, *args, **kwargs):
        if not self.position:
            last_song = Song.objects.filter(album=self.album).order_by('-position').first()
            self.position = 1 if not last_song else last_song.position + 1
        else:
            if self.pk:
                old_position = Song.objects.get(pk=self.pk).position
                if self.position != old_position:
                    raise ValidationError("Position cannot be changed once set.")
        self.clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.length}s)"

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['title', 'album'], name='unique_song_per_album')
        ]
        ordering = ['position']

"""
For the classes 'Playlist' and 'Song', they are under a Many (Optional) to Many (Optional) relationship
We need to translate that into a 1:M:N:1 relation with a bridge entity as PlaylistSong
This bridge entity would have two foreign keys for Playlist and Song.
In the future, Data Wizard would then be able to 'see' the PlaylistSong relation as a Python class and provide us with a serialiser for allowing imports.
We would then use an importable CSV file with two columns, playlist_id and song_id.
In the new relationship:
- Playlist - PlaylistSong would be 1 (optional):M (optional)
- PlaylistSong - Song would be N (optional) to 1 (optional)
"""

class PlaylistSong(models.Model):
    """
    PlaylistSong has the following ORM characteristics:
    - A playlist, which is required
    - A song, which is also required
    
    As mentioned in the comments earlier, this model class would be the bridge entity for Playlist and Song models

    This model allows a single playlist to contain many songs,
    and a single song to appear in many playlists, with a separate join table.
    """
    playlist = models.ForeignKey('Playlist', on_delete=models.CASCADE)
    song = models.ForeignKey('Song', on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['playlist', 'song'], name='unique_song_in_playlist')
        ]
    
    def __str__(self):
        return f"Mapped {self.song.title} → {self.playlist.name}"

class Playlist(models.Model):
    """
    Playlist has the following ORM characteristics:
    - A name (required), with no other constraints
    - A creation date/time, denoted by created_at, which is set automatically
    - One or many songs, via the 'songs' field, which is the ManyToMany Field but we will translate that above with PlaylistSong
    - A visibility level (required), denoted as var visibility, which is the following levels:
        - 0 ('Hidden'), which is default
        - 1 ('Unlisted')
        - 2 ('Public')
    - An owner, of type DottifyUser which is the model we need to call
    """
    class Visibility(models.IntegerChoices):
        HIDDEN = 0, 'Hidden'
        UNLISTED = 1, 'Unlisted'
        PUBLIC = 2, 'Public'

    name = models.CharField(max_length=800)
    created_at = models.DateTimeField(auto_now_add=True)
    visibility = models.IntegerField(choices=Visibility.choices, default=Visibility.HIDDEN)
    owner = models.ForeignKey('DottifyUser', on_delete=models.CASCADE)
    songs = models.ManyToManyField('Song', through='PlaylistSong', related_name='playlists')

    def __str__(self):
        return f"{self.name}"


class Rating(models.Model):
    """
    Rating has the following ORM characteristics:
    - A single numeric value representing the rating (0 to 5)
    - Rating values can only increase in increments of 0.5
    - Ratings can be expressed with one digit and one decimal place (e.g. 4.5, 3.0, 2.5)
    - Invalid ratings have to raise a ValidationError when we validate the model in test case
    """

    def validate_stars(value):
        if value < 0 or value > 5:
            raise ValidationError(f"{value} is out of range (must be between 0 and 5).")
        if (value * 10) % 5 != 0:
            raise ValidationError(f"{value} is not a valid increment (must be in 0.5 steps).")

    song = models.ForeignKey('Song', related_name='ratings', on_delete=models.CASCADE)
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
        """
        Returns the average rating of all ratings for this song.
        """
        return song.ratings.aggregate(Avg('stars'))['stars__avg'] or 0

    @staticmethod
    def get_average_rating_last_7_days(song):
        """
        Returns the average rating of this song's ratings in the last 7 days.
        """
        one_week_ago = timezone.now() - timedelta(days=7)
        recent_ratings = song.ratings.filter(created_at__gte=one_week_ago)
        return recent_ratings.aggregate(Avg('stars'))['stars__avg'] or 0

class Comment(models.Model):
    """
    Comment has the following ORM characteristics:
    - a variable-length text field representing the comment body description. Max 800 characters for CharFields
    - Comment class has no relationships to other entities
    """
    comment_text = models.CharField(max_length=800)
    album = models.ForeignKey('Album', related_name='comments', on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return f"Comment by {self.user.username} on {self.album.title}"
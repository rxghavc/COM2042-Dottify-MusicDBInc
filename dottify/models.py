from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.template.defaultfilters import slugify
from django.core.exceptions import ValidationError
from datetime import date, timedelta
from .models import DottifyUser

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
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='dottify_userprofile')
    display_name = models.CharField(max_length=150)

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
        validators=[MinValueValidator(0), MaxValueValidator(999.99)]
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
    slug = models.SlugField(null=True, blank=True)

    def clean(self):
        if self.release_date and self.release_date > date.today() + timedelta(days=180):
            raise ValidationError("Release date cannot be more than 6 months in the future.")

    def save(self, *args, **kwargs):
        self.slug = slugify(self.title)
        self.clean()
        return super().save(*args, **kwargs)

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
    pass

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
    pass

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
            raise ValidationError(_('%(value)s is out of range (must be between 0 and 5).'),params={'value': value})
        if (value * 10) % 5 != 0:
            raise ValidationError(_('%(value)s is not a valid increment (must be in 0.5 steps).'),params={'value': value})
    
    stars = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        validators=[
            MinValueValidator(0.0),
            MaxValueValidator(5.0),
            validate_stars
        ]
    )

class Comment(models.Model):
    """
    Comment has the following ORM characteristics:
    - a variable-length text field representing the comment body description. Max 800 characters for CharFields
    - Comment class has no relationships to other entities
    """
    comment_text = models.CharField(max_length=800)
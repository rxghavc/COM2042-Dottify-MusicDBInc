from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import (
    DottifyUser,
    Album,
    Song,
    Playlist,
    PlaylistSong,
    Rating,
    Comment
)


class AlbumModelTests(TestCase):

    def setUp(self):
        """Create a DottifyUser to associate with albums where needed."""
        user = User.objects.create_user(
            username='artist1',
            password='testpass'
        )
        self.artist_account = DottifyUser.objects.create(
            user=user,
            display_name='Artist One'
        )

    def test_create_basic_album(self):
        """Test creating a basic album with only required fields."""
        album = Album.objects.create(
            title='First Album',
            artist_name='Artist One',
            release_date=date.today(),
            retail_price=5.99
        )
        self.assertEqual(album.cover_image, 'no_cover.jpg')
        self.assertEqual(album.slug, 'first-album')

    def test_album_with_optional_artist_account_and_format(self):
        """Test creating album with an artist account and format set."""
        album = Album.objects.create(
            title='Live Performance',
            artist_name='Artist One',
            artist_account=self.artist_account,
            format='LIVE',
            release_date=date.today(),
            retail_price=12.50
        )
        self.assertEqual(album.artist_account.display_name, 'Artist One')
        self.assertEqual(album.format, 'LIVE')

    def test_album_allows_zero_retail_price(self):
        """Test that an album can have a retail price of 0."""
        album = Album.objects.create(
            title='Free Mixtape',
            artist_name='DJ Free',
            release_date=date.today(),
            retail_price=0.00
        )
        self.assertEqual(album.retail_price, 0.00)

    def test_slug_is_generated_from_title(self):
        """Slug should automatically be generated when saving."""
        album = Album.objects.create(
            title='Greatest Hits Vol 2',
            artist_name='Pop Star',
            release_date=date.today(),
            retail_price=10.00
        )
        self.assertEqual(album.slug, 'greatest-hits-vol-2')

    def test_album_release_date_within_future_limit(self):
        """Test album creation succeeds if release_date is within 6 months."""
        future_date = date.today() + timedelta(days=170)
        album = Album.objects.create(
            title='Future Sounds',
            artist_name='Time Traveller',
            release_date=future_date,
            retail_price=15.99
        )
        self.assertLessEqual(
            album.release_date,
            date.today() + timedelta(days=180)
        )

    def test_unique_constraint_across_title_artist_and_format(self):
        """Test uniqueness constraint across title, artist_name, and format."""
        Album.objects.create(
            title='Same Album',
            artist_name='Duplicate Artist',
            format='SNGL',
            release_date=date.today(),
            retail_price=5.00
        )
        Album.objects.create(
            title='Same Album',
            artist_name='Duplicate Artist',
            format='LIVE',
            release_date=date.today(),
            retail_price=6.00
        )

        count = Album.objects.filter(title='Same Album').count()
        self.assertEqual(count, 2)

    def test_album_rejects_too_far_future_date(self):
        """Test that a ValidationError is raised if release_date exceeds 6 months."""
        future_date = date.today() + timedelta(days=200)
        album = Album(
            title='Too Far Future Album',
            artist_name='Chronos',
            release_date=future_date,
            retail_price=5.00
        )
        with self.assertRaises(Exception):
            album.full_clean()


class SongModelTests(TestCase):

    def setUp(self):
        """Create an album to attach songs to."""
        self.album = Album.objects.create(
            title='Test Album',
            artist_name='Unit Tester',
            release_date=date.today(),
            retail_price=9.99
        )

    def test_create_single_song(self):
        """Simple test — create one song with valid data."""
        song = Song.objects.create(
            title='Intro Track',
            length=120,
            album=self.album
        )
        self.assertEqual(song.position, 1)
        self.assertEqual(song.title, 'Intro Track')
        self.assertEqual(song.album.title, 'Test Album')

    def test_multiple_songs_auto_increment_position(self):
        """Ensure that songs automatically get increasing position numbers."""
        Song.objects.create(title='Track One', length=150, album=self.album)
        Song.objects.create(title='Track Two', length=200, album=self.album)
        Song.objects.create(title='Track Three', length=180, album=self.album)

        songs = Song.objects.filter(album=self.album).order_by('position')
        self.assertEqual(list(s.position for s in songs), [1, 2, 3])

    def test_song_position_is_not_changed_after_creation(self):
        """Verify that trying to manually update position raises a ValidationError."""
        song = Song.objects.create(
            title='Unmovable Track',
            length=300,
            album=self.album
        )
        song.position = 5
        with self.assertRaises(Exception):
            song.save()

    def test_song_length_validation(self):
        """Ensure that songs shorter than 10 seconds are invalid."""
        song = Song(
            title='Too Short',
            length=5,
            album=self.album
        )
        with self.assertRaises(Exception):
            song.full_clean()

    def test_unique_song_title_per_album(self):
        """Ensure that song titles must be unique within the same album."""
        Song.objects.create(
            title='Unique Track',
            length=100,
            album=self.album
        )
        duplicate = Song(
            title='Unique Track',
            length=150,
            album=self.album
        )
        with self.assertRaises(Exception):
            duplicate.full_clean()

    def test_same_song_title_allowed_in_different_albums(self):
        """Ensure that same song title is allowed in different albums."""
        another_album = Album.objects.create(
            title='Second Album',
            artist_name='Unit Tester',
            release_date=date.today(),
            retail_price=7.99
        )
        Song.objects.create(
            title='Shared Title',
            length=120,
            album=self.album
        )
        Song.objects.create(
            title='Shared Title',
            length=140,
            album=another_album
        )
        self.assertEqual(
            Song.objects.filter(title='Shared Title').count(),
            2
        )

    def test_songs_are_ordered_by_position(self):
        """Ensure songs are returned in order of their position."""
        Song.objects.create(title='Song A', length=100, album=self.album)
        Song.objects.create(title='Song B', length=100, album=self.album)
        Song.objects.create(title='Song C', length=100, album=self.album)

        songs = Song.objects.filter(album=self.album)
        self.assertEqual(
            list(songs.values_list('position', flat=True)),
            [1, 2, 3]
        )


class PlaylistModelTests(TestCase):

    def setUp(self):
        """
        Set up basic test data:
        - Create a DottifyUser as playlist owner
        - Create an album and two songs to use inside playlists
        """
        user = User.objects.create_user(
            username='musicfan',
            password='pw123'
        )
        self.owner = DottifyUser.objects.create(
            user=user,
            display_name='MusicFan101'
        )

        self.album = Album.objects.create(
            title='Starter Album',
            artist_name='The Band',
            release_date=date.today(),
            retail_price=5.99
        )

        self.song1 = Song.objects.create(
            title='Opening Track',
            length=120,
            album=self.album
        )
        self.song2 = Song.objects.create(
            title='Closing Track',
            length=140,
            album=self.album
        )

    def test_create_basic_playlist(self):
        """Create a simple playlist with only required fields and check defaults."""
        playlist = Playlist.objects.create(
            name='My Playlist',
            owner=self.owner
        )
        self.assertEqual(playlist.name, 'My Playlist')
        self.assertEqual(
            playlist.visibility,
            Playlist.Visibility.HIDDEN
        )
        self.assertIsNotNone(playlist.created_at)
        self.assertEqual(playlist.owner.display_name, 'MusicFan101')

    def test_playlist_can_have_multiple_songs(self):
        """Ensure a playlist can hold multiple songs using the through model."""
        playlist = Playlist.objects.create(
            name='Favourites',
            owner=self.owner
        )
        PlaylistSong.objects.create(
            playlist=playlist,
            song=self.song1
        )
        PlaylistSong.objects.create(
            playlist=playlist,
            song=self.song2
        )

        songs_in_playlist = playlist.songs.all()
        self.assertEqual(songs_in_playlist.count(), 2)
        self.assertIn(self.song1, songs_in_playlist)
        self.assertIn(self.song2, songs_in_playlist)

    def test_playlist_visibility_levels(self):
        """Test that visibility levels can be set to all valid options."""
        hidden = Playlist.objects.create(
            name='Hidden Mix',
            owner=self.owner
        )
        unlisted = Playlist.objects.create(
            name='Unlisted Mix',
            owner=self.owner,
            visibility=Playlist.Visibility.UNLISTED
        )
        public = Playlist.objects.create(
            name='Public Mix',
            owner=self.owner,
            visibility=Playlist.Visibility.PUBLIC
        )

        self.assertEqual(hidden.visibility, 0)
        self.assertEqual(unlisted.visibility, 1)
        self.assertEqual(public.visibility, 2)

    def test_playlist_song_relationship_is_unique(self):
        """
        Check that the same song cannot be added to a playlist more than once.
        This ensures the unique constraint on PlaylistSong works as intended.
        """
        playlist = Playlist.objects.create(
            name='No Duplicates',
            owner=self.owner
        )
        PlaylistSong.objects.create(
            playlist=playlist,
            song=self.song1
        )

        with self.assertRaises(Exception):
            PlaylistSong.objects.create(
                playlist=playlist,
                song=self.song1
            )

    def test_multiple_playlists_can_share_songs(self):
        """Confirm that multiple playlists can include the same songs independently."""
        playlist1 = Playlist.objects.create(
            name='Morning Tunes',
            owner=self.owner
        )
        playlist2 = Playlist.objects.create(
            name='Evening Chill',
            owner=self.owner
        )

        PlaylistSong.objects.create(
            playlist=playlist1,
            song=self.song1
        )
        PlaylistSong.objects.create(
            playlist=playlist2,
            song=self.song1
        )

        self.assertEqual(
            self.song1.playlists.count(),
            2
        )

    def test_playlist_created_at_is_auto_now_add(self):
        """Ensure that created_at is automatically populated on creation."""
        playlist = Playlist.objects.create(
            name='AutoDate Playlist',
            owner=self.owner
        )
        self.assertIsNotNone(playlist.created_at)

class RatingModelTests(TestCase):

    def setUp(self):
        self.album = Album.objects.create(
            title='Rated Album',
            artist_name='Tester',
            release_date=date.today(),
            retail_price=9.99
        )
        self.song = Song.objects.create(
            title='Rated Song',
            length=120,
            album=self.album
        )

    def test_create_valid_rating_values(self):
        """Ratings should save correctly for valid values in 0.5 steps."""
        valid_values = [0.0, 1.0, 2.5, 3.5, 4.0, 5.0]
        for value in valid_values:
            rating = Rating(stars=value, song=self.song)
            try:
                rating.full_clean()
            except ValidationError:
                self.fail(
                    f"Rating value {value} "
                    "should be valid but raised ValidationError."
                )

    def test_invalid_rating_too_high(self):
        """Ratings above 5.0 should raise a validation error."""
        rating = Rating(stars=5.5)
        with self.assertRaises(ValidationError):
            rating.full_clean()

    def test_invalid_rating_too_low(self):
        """Ratings below 0.0 should raise a validation error."""
        rating = Rating(stars=-0.5)
        with self.assertRaises(ValidationError):
            rating.full_clean()

    def test_invalid_rating_increment(self):
        """Ratings not in 0.5 steps should raise a validation error."""
        rating = Rating(stars=3.7)
        with self.assertRaises(ValidationError):
            rating.full_clean()

    def test_rating_decimal_precision(self):
        rating = Rating(stars=4.5, song=self.song)
        rating.full_clean()
        rating.save()
        self.assertEqual(float(rating.stars), 4.5)


class CommentModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="tester",
            password="pw"
        )
        self.album = Album.objects.create(
            title="Album X",
            artist_name="Tester",
            release_date=date.today(),
            retail_price=9.99
        )

    def test_create_simple_comment(self):
        """Creating a normal short comment should work fine."""
        comment = Comment.objects.create(
            comment_text="This album is amazing!",
            album=self.album,
            user=self.user
        )
        self.assertEqual(comment.comment_text, "This album is amazing!")
        self.assertEqual(comment.album, self.album)
        self.assertEqual(comment.user, self.user)

    def test_create_comment_exactly_800_characters(self):
        """Comments exactly 800 characters long should still be valid."""
        text = "abcd" * 200
        comment = Comment(
            comment_text=text,
            album=self.album,
            user=self.user
        )
        try:
            comment.full_clean()
        except ValidationError:
            self.fail("Comment with exactly 800 characters should be valid.")

    def test_comment_too_long_fails(self):
        """Comments longer than 800 characters should raise a validation error."""
        text = "abcd" * 201
        comment = Comment(
            comment_text=text,
            album=self.album,
            user=self.user
        )
        with self.assertRaises(ValidationError):
            comment.full_clean()

    def test_comment_field_is_required(self):
        """Comment text cannot be empty."""
        comment = Comment(
            comment_text="",
            album=self.album,
            user=self.user
        )
        with self.assertRaises(ValidationError):
            comment.full_clean()

from datetime import date, timedelta

from django.contrib.auth.models import Group, User
from django.template.defaultfilters import slugify
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from dottify.models import (
    Album,
    Comment,
    Song,
    Playlist,
    Rating,
    DottifyUser
)


def create_groups():
    Group.objects.get_or_create(name="Artist")
    Group.objects.get_or_create(name="DottifyAdmin")

class ViewsTestCase(TestCase):

    def setUp(self):
        create_groups()
        self.client = Client()

        self.travis = User.objects.create_user(
            "travisscott",
            password="cactusjack"
        )
        self.raghav = User.objects.create_user(
            "raghav",
            password="pw123"
        )
        self.normal = User.objects.create_user(
            "normaluser",
            password="pw1234"
        )

        self.travis.groups.add(Group.objects.get(name="Artist"))
        self.raghav.groups.add(Group.objects.get(name="DottifyAdmin"))

        self.travis_d = DottifyUser.objects.create(
            user=self.travis,
            display_name="Travis Scott"
        )
        self.raghav_d = DottifyUser.objects.create(
            user=self.raghav,
            display_name="Raghav Commandur"
        )
        self.normal_d = DottifyUser.objects.create(
            user=self.normal,
            display_name="Normal User"
        )

        self.travis_album = Album.objects.create(
            title="Utopia",
            artist_name="Travis Scott",
            artist_account=self.travis_d,
            release_date=date.today(),
            retail_price=9.99
        )

        self.other_album = Album.objects.create(
            title="AstroWorld",
            artist_name="Not Travis",
            release_date=date.today(),
            retail_price=5.00
        )

        self.song = Song.objects.create(
            title="FE!N",
            length=120,
            album=self.travis_album
        )


class HomeViewTests(ViewsTestCase):

    def test_home_anonymous_sees_public_playlists_and_albums(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("albums", response.context)

    def test_home_artist_sees_only_their_albums(self):
        self.client.login(
            username="travisscott",
            password="cactusjack"
        )
        response = self.client.get(reverse("home"))
        self.assertEqual(
            list(response.context["albums"]),
            [self.travis_album]
        )

    def test_home_admin_sees_everything(self):
        self.client.login(
            username="raghav",
            password="pw123"
        )
        response = self.client.get(reverse("home"))
        self.assertEqual(
            len(response.context["albums"]),
            Album.objects.count()
        )
        self.assertEqual(
            len(response.context["songs"]),
            Song.objects.count()
        )


class AlbumSearchTests(ViewsTestCase):

    def test_search_unauthorized_returns_401(self):
        response = self.client.get(
            reverse("album-search"),
            {"q": "Utopia"}
        )
        self.assertEqual(response.status_code, 401)

    def test_search_logged_in(self):
        self.client.login(
            username="travisscott",
            password="cactusjack"
        )
        response = self.client.get(
            reverse("album-search"),
            {"q": "Utopia"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.travis_album, response.context["albums"])


class AlbumCreateTests(ViewsTestCase):

    def test_create_album_unauthenticated_redirect(self):
        response = self.client.get(reverse("album-create"))
        self.assertEqual(response.status_code, 302)

    def test_create_album_as_artist(self):
        self.client.login(
            username="travisscott",
            password="cactusjack"
        )
        response = self.client.post(
            reverse("album-create"),
            {
                "title": "Birds in the Trap",
                "artist_name": "Travis Scott",
                "release_date": date.today(),
                "retail_price": "9.99",
                "format": "DLUX"
            }
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Album.objects.filter(title="Birds in the Trap").exists()
        )


class AlbumDetailTests(ViewsTestCase):

    def test_detail_public_allowed(self):
        response = self.client.get(
            reverse("album-detail-slug", kwargs={
                "pk": self.travis_album.id,
                "slug": self.travis_album.slug
            })
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("songs", response.context)


class AlbumUpdateTests(ViewsTestCase):

    def test_artist_can_edit_own_album(self):
        self.client.login(
            username="travisscott",
            password="cactusjack"
        )
        response = self.client.get(
            reverse("album-edit", args=[self.travis_album.id])
        )
        self.assertEqual(response.status_code, 200)

    def test_artist_cannot_edit_other_album(self):
        self.client.login(
            username="travisscott",
            password="cactusjack"
        )
        response = self.client.get(
            reverse("album-edit", args=[self.other_album.id])
        )
        self.assertEqual(response.status_code, 403)


class AlbumDeleteTests(ViewsTestCase):

    def test_admin_can_delete(self):
        self.client.login(username="raghav", password="pw123")
        response = self.client.post(
            reverse("album-delete", args=[self.travis_album.id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Album.objects.filter(id=self.travis_album.id).exists()
        )


class SongCreateTests(ViewsTestCase):

    def test_artist_cannot_add_song_to_other_album(self):
        self.client.login(
            username="travisscott",
            password="cactusjack"
        )
        response = self.client.post(
            reverse("song-create"),
            {
                "title": "Blocked Song",
                "length": 150,
                "album": self.other_album.id
            }
        )
        self.assertEqual(response.status_code, 403)

    def test_artist_can_add_song_to_own_album(self):
        self.client.login(
            username="travisscott",
            password="cactusjack"
        )
        response = self.client.post(
            reverse("song-create"),
            {
                "title": "MY EYES",
                "length": 145,
                "album": self.travis_album.id
            }
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Song.objects.filter(title="MY EYES").exists())


class UserDetailTests(ViewsTestCase):

    def test_user_detail_redirects_to_correct_slug(self):
        url = reverse(
            "user-detail",
            kwargs={
                "pk": self.normal_d.id,
                "slug": "bad-slug"
            }
        )
        response = self.client.get(url)
        correct = slugify(self.normal_d.display_name)
        self.assertEqual(response.status_code, 302)
        self.assertIn(correct, response.url)


class AlbumDetailCommentTests(ViewsTestCase):

    def setUp(self):
        super().setUp()
        self.comment = Comment.objects.create(
            comment_text="Amazing album!",
            album=self.travis_album,
            user=self.normal
        )

    def test_album_detail_displays_comments_in_context(self):
        url = reverse(
            "album-detail-slug",
            kwargs={
                "pk": self.travis_album.id,
                "slug": self.travis_album.slug
            }
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertIn(self.comment, response.context["comments"])

    def test_album_detail_uses_display_name(self):
        url = reverse(
            "album-detail-slug",
            kwargs={
                "pk": self.travis_album.id,
                "slug": self.travis_album.slug
            }
        )
        response = self.client.get(url)

        comment_from_context = response.context["comments"][0]
        self.assertEqual(
            comment_from_context.user.dottifyuser.display_name,
            "Normal User"
        )


class AlbumDetailRatingTests(ViewsTestCase):

    def setUp(self):
        super().setUp()

        old_timestamp = timezone.now() - timedelta(days=30)
        
        self.rating_old = Rating.objects.create(
            song=self.song,
            stars=4.0,
        )
        Rating.objects.filter(
            id=self.rating_old.id
        ).update(created_at=old_timestamp)

        self.rating_recent = Rating.objects.create(
            song=self.song,
            stars=5.0
        )

    def test_album_detail_contains_song_ratings(self):
        url = reverse(
            "album-detail-slug",
            kwargs={
                "pk": self.travis_album.id,
                "slug": self.travis_album.slug
            }
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        song_ratings = response.context["song_ratings"]
        self.assertEqual(len(song_ratings), 1)

        entry = song_ratings[0]
        self.assertEqual(entry["song"], self.song)
        self.assertEqual(entry["all_time"], "4.5")
        self.assertEqual(entry["recent"], "5.0")

    def test_rating_format_one_decimal_place(self):
        url = reverse(
            "album-detail-slug",
            kwargs={
                "pk": self.travis_album.id,
                "slug": self.travis_album.slug
            }
        )
        response = self.client.get(url)

        ratings = response.context["song_ratings"][0]

        self.assertRegex(ratings["all_time"], r"^\d\.\d$")
        self.assertRegex(ratings["recent"], r"^\d\.\d$")

class HomeTotalResultsTests(ViewsTestCase):

    def test_homepage_total_results_anonymous(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)

        expected = Album.objects.count()
        self.assertEqual(response.context["total_results"], expected)

    def test_homepage_total_results_artist(self):
        self.client.login(
            username="travisscott",
            password="cactusjack"
        )
        response = self.client.get(reverse("home"))

        expected = Album.objects.filter(
            artist_account=self.travis_d
        ).count()
        self.assertEqual(response.context["total_results"], expected)

    def test_homepage_total_results_admin(self):
        self.client.login(
            username="raghav",
            password="pw123"
        )
        response = self.client.get(reverse("home"))

        expected = Album.objects.count()
        self.assertEqual(response.context["total_results"], expected)
from decimal import Decimal
from datetime import date, timedelta

from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Album, Song, Playlist, DottifyUser


class APITests(APITestCase):
    """API endpoint tests for albums, songs, playlists, and statistics."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='future',
            email='future@trap.com',
            password='pluto'
        )
        self.dottify_user = DottifyUser.objects.create(
            user=self.user,
            display_name='FutureHendrix'
        )

        self.future_album = Album.objects.create(
            title='I NEVER LIKED YOU',
            artist_name='Future',
            format='DLUX',
            release_date='2022-04-29',
            retail_price=Decimal('14.99')
        )

        self.gunna_album = Album.objects.create(
            title='DS4EVER',
            artist_name='Gunna',
            format='DLUX',
            release_date='2022-01-07',
            retail_price=Decimal('13.49')
        )

        self.song_future = Song.objects.create(
            title='Wait For U',
            length=217,
            album=self.future_album
        )
        self.song_gunna = Song.objects.create(
            title='Pushin P',
            length=195,
            album=self.gunna_album
        )

        self.playlist = Playlist.objects.create(
            name='Toxic Trap Playlist',
            owner=self.dottify_user,
            visibility=2
        )
        self.playlist.songs.add(self.song_future, self.song_gunna)

    def test_create_valid_album(self):
        data = {
            "title": "AftërLyfe",
            "artist_name": "Yeat",
            "release_date": "2023-02-24",
            "retail_price": "11.99"
        }
        response = self.client.post('/api/albums/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Album.objects.filter(title='AftërLyfe').exists())

    def test_create_valid_song(self):
        data = {
            "title": "Too Easy",
            "length": 175,
            "album": self.gunna_album.id
        }
        response = self.client.post('/api/songs/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Song.objects.filter(title='Too Easy').exists())

    def test_get_album_detail(self):
        response = self.client.get(f'/api/albums/{self.future_album.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['title'], 'I NEVER LIKED YOU')

    def test_get_song_detail(self):
        response = self.client.get(f'/api/songs/{self.song_future.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['title'], 'Wait For U')

    def test_update_album_title(self):
        data = {"title": "I STILL NEVER LIKED YOU"}
        response = self.client.patch(
            f'/api/albums/{self.future_album.id}/',
            data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.future_album.refresh_from_db()
        self.assertEqual(self.future_album.title, "I STILL NEVER LIKED YOU")

    def test_update_song_length(self):
        data = {"length": 230}
        response = self.client.patch(
            f'/api/songs/{self.song_future.id}/',
            data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.song_future.refresh_from_db()
        self.assertEqual(self.song_future.length, 230)

    def test_delete_album(self):
        response = self.client.delete(
            f'/api/albums/{self.gunna_album.id}/'
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            Album.objects.filter(id=self.gunna_album.id).exists()
        )

    def test_delete_song(self):
        response = self.client.delete(
            f'/api/songs/{self.song_gunna.id}/'
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Song.objects.filter(id=self.song_gunna.id).exists())

    def test_album_release_date_too_far_future(self):
        future_date = (date.today() + timedelta(days=190)).isoformat()
        data = {
            "title": "Ultra Pluto",
            "artist_name": "Future",
            "release_date": future_date,
            "retail_price": "12.00"
        }
        response = self.client.post('/api/albums/', data, format='json')
        self.assertIn(
            response.status_code,
            [status.HTTP_400_BAD_REQUEST, status.HTTP_500_INTERNAL_SERVER_ERROR]
        )

    def test_song_length_too_short(self):
        data = {
            "title": "Intro (skit)",
            "length": 5,
            "album": self.future_album.id
        }
        response = self.client.post('/api/songs/', data, format='json')
        self.assertIn(
            response.status_code,
            [status.HTTP_400_BAD_REQUEST, status.HTTP_500_INTERNAL_SERVER_ERROR]
        )

    def test_private_playlist_not_listed(self):
        Playlist.objects.create(
            name='Unreleased Gems',
            owner=self.dottify_user,
            visibility=0
        )
        response = self.client.get('/api/playlists/')
        playlist_names = [p['name'] for p in response.json()]

        self.assertNotIn('Unreleased Gems', playlist_names)

    def test_statistics_endpoint(self):
        response = self.client.get('/api/statistics/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        stats = response.json()
        self.assertGreaterEqual(stats['album_count'], 2)
        self.assertGreaterEqual(stats['user_count'], 1)
        self.assertTrue(isinstance(stats['song_length_average'], (int, float)))

from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import (
    TemplateView,
    ListView,
    DetailView,
    CreateView,
    UpdateView,
    DeleteView
)
from django.urls import reverse_lazy
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    UserPassesTestMixin
)
from django.http import (
    HttpResponseForbidden,
    HttpResponseRedirect,
    HttpResponse
)
from django.template.defaultfilters import slugify

from .models import (
    Album,
    Song,
    Playlist,
    DottifyUser,
    Rating,
    Comment
)
from .forms import AlbumForm, SongForm


class HomeView(TemplateView):
    template_name = "dottify/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        albums = Album.objects.all()
        playlists = Playlist.objects.filter(visibility=2)
        songs = Song.objects.none()

        if user.is_authenticated:
            is_artist = user.groups.filter(name="Artist").exists()
            is_admin = user.groups.filter(name="DottifyAdmin").exists()

            if is_admin:
                albums = Album.objects.all()
                playlists = Playlist.objects.all()
                songs = Song.objects.all()
            elif is_artist:
                try:
                    artist_account = DottifyUser.objects.get(user=user)
                    albums = Album.objects.filter(artist_account=artist_account)
                    playlists = Playlist.objects.none()
                except DottifyUser.DoesNotExist:
                    albums = Album.objects.none()
            else:
                try:
                    dottify_user = DottifyUser.objects.get(user=user)
                    playlists = Playlist.objects.filter(owner=dottify_user)
                    albums = Album.objects.none()
                except DottifyUser.DoesNotExist:
                    playlists = Playlist.objects.none()

            context["is_artist"] = is_artist
            context["is_admin"] = is_admin

        context["albums"] = albums
        context["playlists"] = playlists
        context["songs"] = songs
        context["total_results"] = albums.count()
        return context


class AlbumSearchView(LoginRequiredMixin, ListView):
    model = Album
    template_name = "dottify/album_list.html"
    context_object_name = "albums"
    login_url = '/accounts/login/'
    redirect_field_name = 'next'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return HttpResponse("Unauthorized", status=401)
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        query = self.request.GET.get("q", "")
        return Album.objects.filter(title__icontains=query) if query else Album.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "")
        return context


class AlbumCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Album
    form_class = AlbumForm
    template_name = "dottify/album_form.html"
    success_url = reverse_lazy("home")

    def test_func(self):
        return self.request.user.groups.filter(
            name__in=["Artist", "DottifyAdmin"]
        ).exists()

    def form_valid(self, form):
        form.instance.artist_account = self.request.user.dottifyuser
        return super().form_valid(form)


class AlbumDetailView(DetailView):
    model = Album
    template_name = "dottify/album_detail.html"
    context_object_name = "album"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        album = self.object
        user = self.request.user

        context["songs"] = album.songs.all()
        context["comments"] = album.comments.all()

        song_ratings = []
        for song in album.songs.all():
            all_time_avg = Rating.get_average_rating_all_time(song)
            recent_avg = Rating.get_average_rating_last_7_days(song)

            song_ratings.append({
                'song': song,
                'all_time': f"{all_time_avg:.1f}",
                'recent': f"{recent_avg:.1f}"
            })

        context["song_ratings"] = song_ratings

        context["can_edit"] = False
        context["can_delete"] = False
        context["can_edit_songs"] = False

        if user.is_authenticated:
            if user.groups.filter(name="DottifyAdmin").exists():
                context["can_edit"] = True
                context["can_delete"] = True
                context["can_edit_songs"] = True

            elif user.groups.filter(name="Artist").exists():
                try:
                    if album.artist_account == user.dottifyuser:
                        context["can_edit"] = True
                        context["can_delete"] = True
                        context["can_edit_songs"] = True
                except Exception:
                    pass

        return context


class AlbumUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Album
    form_class = AlbumForm
    template_name = "dottify/album_form.html"
    success_url = reverse_lazy("home")

    def test_func(self):
        user = self.request.user
        album = self.get_object()

        if user.groups.filter(name="DottifyAdmin").exists():
            return True

        if user.groups.filter(name="Artist").exists():
            try:
                return album.artist_account == user.dottifyuser
            except DottifyUser.DoesNotExist:
                return False

        return False

    def handle_no_permission(self):
        return HttpResponseForbidden(
            "403 Forbidden: You cannot edit this album."
        )


class AlbumDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Album
    template_name = "dottify/album_confirm_delete.html"
    success_url = reverse_lazy("home")

    def test_func(self):
        user = self.request.user
        album = self.get_object()

        if user.groups.filter(name="DottifyAdmin").exists():
            return True

        if user.groups.filter(name="Artist").exists():
            try:
                return album.artist_account == user.dottifyuser
            except DottifyUser.DoesNotExist:
                return False

        return False

    def handle_no_permission(self):
        return HttpResponseForbidden(
            "403 Forbidden: You cannot delete this album."
        )

class SongCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Song
    form_class = SongForm
    template_name = "dottify/song_form.html"
    success_url = reverse_lazy("home")

    def test_func(self):
        return self.request.user.groups.filter(
            name__in=["Artist", "DottifyAdmin"]
        ).exists()

    def form_valid(self, form):
        user = self.request.user

        if user.groups.filter(name="DottifyAdmin").exists():
            return super().form_valid(form)

        try:
            dottify_user = user.dottifyuser
        except DottifyUser.DoesNotExist:
            return HttpResponseForbidden(
                "403 Forbidden: No artist account found."
            )

        album = form.cleaned_data['album']
        if album.artist_account != dottify_user:
            return HttpResponseForbidden(
                "403 Forbidden: You do not own this album."
            )

        return super().form_valid(form)


class SongDetailView(DetailView):
    model = Song
    template_name = "dottify/song_detail.html"
    context_object_name = "song"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        song = self.object

        all_time = Rating.get_average_rating_all_time(song)
        recent = Rating.get_average_rating_last_7_days(song)

        context["rating_all_time"] = f"{all_time:.1f}"
        context["rating_recent"] = f"{recent:.1f}"

        return context

class SongUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Song
    form_class = SongForm
    template_name = "dottify/song_form.html"
    success_url = reverse_lazy("home")

    def test_func(self):
        user = self.request.user
        song = self.get_object()
        album = song.album

        if user.groups.filter(name="DottifyAdmin").exists():
            return True

        if user.groups.filter(name="Artist").exists():
            try:
                return album.artist_account == user.dottifyuser
            except DottifyUser.DoesNotExist:
                return False

        return False

    def handle_no_permission(self):
        return HttpResponseForbidden(
            "403 Forbidden: You cannot edit this song."
        )


class SongDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Song
    template_name = "dottify/song_confirm_delete.html"

    def get_success_url(self):
        album = self.get_object().album
        return reverse_lazy(
            "album-detail-slug",
            kwargs={
                "pk": album.id,
                "slug": slugify(album.title)
            }
        )

    def test_func(self):
        user = self.request.user
        song = self.get_object()

        if user.groups.filter(name="DottifyAdmin").exists():
            return True

        if user.groups.filter(name="Artist").exists():
            try:
                return song.album.artist_account == user.dottifyuser
            except DottifyUser.DoesNotExist:
                return False

        return False

    def handle_no_permission(self):
        return HttpResponseForbidden(
            "403 Forbidden: You cannot delete this song."
        )


class UserDetailView(DetailView):
    model = DottifyUser
    template_name = "dottify/user_detail.html"
    context_object_name = "duser"

    def get(self, request, *args, **kwargs):
        user = self.get_object()
        correct_slug = slugify(user.display_name)

        if self.kwargs.get('slug') != correct_slug:
            return redirect('user-detail', pk=user.id, slug=correct_slug)

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        duser = self.object
        context['playlists'] = Playlist.objects.filter(owner=duser)
        return context


class UserDetailRedirectView(DetailView):
    model = DottifyUser

    def get(self, request, *args, **kwargs):
        user = self.get_object()
        correct_slug = slugify(user.display_name)
        return redirect('user-detail', pk=user.id, slug=correct_slug)

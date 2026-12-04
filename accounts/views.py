from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_not_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import DeleteAccountForm, RegistrationForm


@login_not_required
def register(request):
    if request.user.is_authenticated:
        return redirect("training:workout")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("training:workout")
    return render(request, "accounts/register.html", {"form": form})


def account(request):
    return render(request, "accounts/account.html")


class PasswordChangeView(auth_views.PasswordChangeView):
    """Django's password change, which keeps the user logged in, plus a message."""

    def form_valid(self, form):
        messages.success(self.request, "Password changed.")
        return super().form_valid(form)


@require_http_methods(["GET", "POST"])
def delete_account(request):
    """Delete the logged-in user's account after a password check (POST only).

    Related data is removed by CASCADE; each deleted set's video file is
    removed after commit by the ``post_delete`` signal in ``training.signals``.
    """
    form = DeleteAccountForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, "Your account has been deleted.")
        return redirect("accounts:login")
    return render(request, "accounts/delete.html", {"form": form})

"""Sign in and sign out.

Reading is public: anyone can browse prices, farms and records. Every
change (adding, editing or deleting a farm's records, and approving or
rejecting auction labels) needs a signed-in user. For now there is one
shared account for every farmer, set by FARMER_USERNAME and
FARMER_PASSWORD (default farmer / 123).
"""
import functools
import hmac
from urllib.parse import urlsplit

from flask import (Blueprint, current_app, flash, g, redirect, render_template, request,
                   session, url_for)

bp = Blueprint("auth", __name__)


@bp.before_app_request
def load_user():
    g.user = session.get("user")


@bp.app_context_processor
def sign_in_url():
    """The header's Sign in link comes back to the page it was clicked on."""
    def url(next_page=None):
        return url_for("auth.login", next=next_page or request.full_path.rstrip("?"))
    return {"sign_in_url": url}


def safe_next(target):
    """A path on this site to return to, or None. Never another site."""
    if not target:
        return None
    parts = urlsplit(target)
    if parts.netloc and parts.netloc != request.host:
        return None
    path = parts.path or "/"
    if not path.startswith("/") or path.startswith("//"):
        return None
    return path + (f"?{parts.query}" if parts.query else "")


def login_required(view):
    """Send a visitor who is not signed in to the sign-in page, then back."""
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            flash("Sign in to make changes. Browsing stays open to everyone.", "error")
            # A form page comes back to itself; a button press comes back to
            # the page the button was on.
            back = request.url if request.method == "GET" else request.referrer
            return redirect(url_for("auth.login", next=safe_next(back)))
        return view(**kwargs)
    return wrapped


@bp.route("/login", methods=["GET", "POST"])
def login():
    next_page = safe_next(request.values.get("next"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        good_user = hmac.compare_digest(username.encode(),
                                        current_app.config["FARMER_USERNAME"].encode())
        good_password = hmac.compare_digest(password.encode(),
                                            current_app.config["FARMER_PASSWORD"].encode())
        if good_user and good_password:
            session.clear()
            session["user"] = username
            flash(f"Signed in as {username}.")
            return redirect(next_page or url_for("main.home"))
        flash("That username and password do not match.", "error")
        return render_template("login.html", next_page=next_page, username=username), 401
    return render_template("login.html", next_page=next_page, username="")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Signed out.")
    return redirect(url_for("main.home"))

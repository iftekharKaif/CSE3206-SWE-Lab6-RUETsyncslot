"""Module 1 (Identity): login, logout and role checks."""
from functools import wraps

from flask import (Blueprint, flash, g, redirect, render_template, request,
                   session, url_for)

from ..context import get_repo

bp = Blueprint("auth", __name__)


@bp.before_app_request
def load_user():
    user_id = session.get("user_id")
    g.user = get_repo().get_user(user_id) if user_id else None


@bp.app_context_processor
def inject_user():
    unread = 0
    if g.get("user"):
        unread = get_repo().unread_count(g.user.id)
    return {"current_user": g.get("user"), "unread": unread}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("auth.login"))
            if g.user.role not in roles:
                flash("You are not allowed to open that page.", "error")
                return redirect(url_for("dashboard.index"))
            return view(*args, **kwargs)
        return wrapped
    return decorator


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = get_repo().check_login(request.form.get("username", ""),
                                      request.form.get("password", ""))
        if user:
            session.clear()
            session["user_id"] = user.id
            flash(f"Welcome, {user.full_name}.", "success")
            return redirect(url_for("dashboard.index"))
        flash("Wrong username or password.", "error")
    return render_template("login.html")


@bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))

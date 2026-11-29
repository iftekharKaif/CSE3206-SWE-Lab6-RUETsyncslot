"""Module 5 (UI): the in-app notification inbox."""
from flask import Blueprint, g, render_template

from ..context import get_repo
from .auth import login_required

bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@bp.route("/")
@login_required
def index():
    repo = get_repo()
    items = repo.notifications_of(g.user.id)
    repo.mark_all_read(g.user.id)
    return render_template("notifications.html", items=items)

"""Module 3: teachers mark an upcoming class as cancelled (slot freed)."""
from datetime import date as Date
from datetime import timedelta

from flask import (Blueprint, flash, g, redirect, render_template, request,
                   url_for)

from ..config import PERIODS
from ..context import get_services
from ..services.cancellation import CancellationError
from .auth import roles_required

bp = Blueprint("cancel", __name__, url_prefix="/cancel")


def upcoming_classes(repo, user, days=7):
    entries = repo.list_routine() if user.role == "admin" else repo.routine_for_teacher(user.id)
    rows = []
    for offset in range(days):
        day = Date.today() + timedelta(days=offset)
        for entry in entries:
            if entry.day == day.strftime("%A"):
                rows.append({"date": day.isoformat(), "entry": entry,
                             "cancelled": repo.is_cancelled(entry.id, day.isoformat())})
    rows.sort(key=lambda r: (r["date"], r["entry"].period))
    return rows


@bp.route("/", methods=["GET", "POST"])
@roles_required("teacher", "admin")
def index():
    services = get_services()
    if request.method == "POST":
        try:
            slot = services.cancellation.cancel_class(
                g.user, int(request.form["routine_id"]), request.form["date"])
            status = "allocated to a queued request" if services.repo.booking_on_slot(slot.id) \
                else "now available for booking"
            flash(f"Class cancelled. The slot is {status}.", "success")
        except CancellationError as exc:
            flash(str(exc), "error")
        return redirect(url_for("cancel.index"))
    return render_template("cancel.html", rows=upcoming_classes(services.repo, g.user),
                           periods=PERIODS, room_name=services.repo.room_name)

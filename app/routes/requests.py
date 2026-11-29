"""Module 2 (UI): request a room and view the FCFS queues."""
from flask import (Blueprint, flash, g, redirect, render_template, request,
                   url_for)

from ..config import PERIODS
from ..context import get_services
from ..services.builder import BookingRequestBuilder, BuilderError
from .auth import login_required, roles_required

bp = Blueprint("requests", __name__, url_prefix="/requests")


def all_sections(repo):
    return sorted({e.section for e in repo.list_routine()})


@bp.route("/", methods=["GET", "POST"])
@roles_required("teacher", "cr")
def index():
    services = get_services()
    repo = services.repo
    if request.method == "POST":
        form = request.form
        section = g.user.section if g.user.role == "cr" else form.get("section")
        builder = (BookingRequestBuilder()
                   .requested_by(g.user.id)
                   .for_section(section)
                   .for_course(form.get("course")))
        if form.get("kind") == "specific":
            room = form.get("room_id")
            builder.specific_room(int(room) if room else None)
        elif form.get("kind") == "any":
            builder.any_room()
        try:
            booking = services.engine.submit(builder.build())
        except BuilderError as exc:
            flash(str(exc), "error")
            return redirect(url_for("requests.index"))
        if booking:
            flash("Room allocated instantly! Check your notifications.", "success")
        else:
            flash("No matching free slot yet. Your request is queued (FCFS).", "info")
        return redirect(url_for("requests.index"))

    mine = [(r, repo.booking_for_request(r.id)) for r in repo.requests_of_user(g.user.id)]
    return render_template("requests.html", mine=mine, rooms=repo.list_rooms(),
                           sections=all_sections(repo), periods=PERIODS,
                           room_name=repo.room_name)


@bp.route("/queue")
@login_required
def queue():
    services = get_services()
    repo = services.repo
    queues = services.engine.queues
    specific = [(room, queues.specific_queue(room.id)) for room in repo.list_rooms()]
    return render_template("queue.html", any_queue=queues.any_queue(), specific=specific,
                           user_name=lambda uid: repo.get_user(uid).full_name)

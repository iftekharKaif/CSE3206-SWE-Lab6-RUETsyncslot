"""Calendar-grid dashboard and the weekly routine (Module 1)."""
import sqlite3
from datetime import date as Date
from datetime import timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..config import PERIODS, WORKING_DAYS
from ..context import get_repo
from .auth import login_required, roles_required

bp = Blueprint("dashboard", __name__)


def build_grid(repo, day):
    """Return {(period, room_id): cell} describing room occupancy on a date."""
    iso_date = day.isoformat()
    routine = repo.routine_on_day(day.strftime("%A"))
    slots = {s.routine_id: s for s in repo.slots_on_date(iso_date)}
    grid = {}
    for entry in routine:
        cell = {"state": "class", "label": f"{entry.course} · {entry.section}"}
        slot = slots.get(entry.id)
        if slot and slot.status == "allocated":
            req = repo.booking_on_slot(slot.id)
            cell = {"state": "makeup", "label": f"{req.course} · {req.section} (makeup)"}
        elif slot:
            cell = {"state": "freed", "label": f"Freed ({entry.course})"}
        grid[(entry.period, entry.room_id)] = cell
    return grid


@bp.route("/")
@login_required
def index():
    repo = get_repo()
    iso_date = request.args.get("date") or Date.today().isoformat()
    try:
        chosen = Date.fromisoformat(iso_date)
    except ValueError:
        chosen = Date.today()
    iso_date = chosen.isoformat()
    week = [chosen + timedelta(days=i) for i in range(-3, 4)]
    return render_template(
        "dashboard.html",
        rooms=repo.list_rooms(), periods=PERIODS, grid=build_grid(repo, chosen),
        date=iso_date, day=chosen.strftime("%A"), week=week,
        free_slots=repo.available_slots(Date.today().isoformat()),
        room_name=repo.room_name,
    )


@bp.route("/routine", methods=["GET", "POST"])
@login_required
def routine():
    repo = get_repo()
    if request.method == "POST":
        return add_routine_entry(repo)
    by_day = {day: [] for day in WORKING_DAYS}
    for entry in repo.list_routine():
        by_day.setdefault(entry.day, []).append(entry)
    for entries in by_day.values():
        entries.sort(key=lambda e: e.period)
    return render_template("routine.html", by_day=by_day, periods=PERIODS, days=WORKING_DAYS,
                           rooms=repo.list_rooms(), room_name=repo.room_name,
                           teachers=repo.users_with_role("teacher"),
                           user_name=lambda uid: repo.get_user(uid).full_name if uid else "-")


@roles_required("admin")
def add_routine_entry(repo):
    form = request.form
    try:
        repo.add_routine(form["day"], int(form["period"]), int(form["room_id"]),
                         form["section"].strip(), form["course"].strip(),
                         int(form["teacher_id"]) if form.get("teacher_id") else None)
        flash("Routine entry added.", "success")
    except sqlite3.IntegrityError:
        flash("That room or section is already busy in this period.", "error")
    except (KeyError, ValueError):
        flash("Please fill in every field.", "error")
    return redirect(url_for("dashboard.routine"))

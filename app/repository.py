"""Repository: the only class that talks SQL.

Every service receives a Repository object, so in unit tests the
database can be replaced by a mock (see tests/unit).
"""
from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

from .models import (Booking, BookingRequest, FreedSlot, Room, RoutineEntry,
                     User)


def now_iso():
    return datetime.now().isoformat(timespec="microseconds")


class Repository:
    def __init__(self, conn):
        self.conn = conn

    # ---------------- users ----------------
    def add_user(self, username, password, full_name, email, role, section=None):
        cur = self.conn.execute(
            "INSERT INTO users (username, password_hash, full_name, email, role, section)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (username, generate_password_hash(password), full_name, email, role, section),
        )
        self.conn.commit()
        return cur.lastrowid

    def get_user(self, user_id):
        row = self.conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._user(row)

    def check_login(self, username, password):
        row = self.conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        if row and check_password_hash(row["password_hash"], password):
            return self._user(row)
        return None

    def users_with_role(self, role):
        rows = self.conn.execute(
            "SELECT * FROM users WHERE role = ? ORDER BY full_name", (role,)
        ).fetchall()
        return [self._user(r) for r in rows]

    def users_of_section(self, section, role="cr"):
        rows = self.conn.execute(
            "SELECT * FROM users WHERE section = ? AND role = ?", (section, role)
        ).fetchall()
        return [self._user(r) for r in rows]

    @staticmethod
    def _user(row):
        if row is None:
            return None
        return User(row["id"], row["username"], row["full_name"], row["email"],
                    row["role"], row["section"])

    # ---------------- rooms ----------------
    def add_room(self, name, kind):
        cur = self.conn.execute("INSERT INTO rooms (name, kind) VALUES (?, ?)", (name, kind))
        self.conn.commit()
        return cur.lastrowid

    def list_rooms(self):
        rows = self.conn.execute("SELECT * FROM rooms ORDER BY name").fetchall()
        return [Room(r["id"], r["name"], r["kind"]) for r in rows]

    def room_name(self, room_id):
        row = self.conn.execute("SELECT name FROM rooms WHERE id = ?", (room_id,)).fetchone()
        return row["name"] if row else "?"

    # ---------------- routine ----------------
    def add_routine(self, day, period, room_id, section, course, teacher_id=None):
        cur = self.conn.execute(
            "INSERT INTO routine (day, period, room_id, section, course, teacher_id)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (day, period, room_id, section, course, teacher_id),
        )
        self.conn.commit()
        return cur.lastrowid

    def get_routine(self, routine_id):
        row = self.conn.execute("SELECT * FROM routine WHERE id = ?", (routine_id,)).fetchone()
        return self._routine(row)

    def list_routine(self):
        rows = self.conn.execute("SELECT * FROM routine ORDER BY day, period").fetchall()
        return [self._routine(r) for r in rows]

    def routine_for_teacher(self, teacher_id):
        rows = self.conn.execute(
            "SELECT * FROM routine WHERE teacher_id = ? ORDER BY period", (teacher_id,)
        ).fetchall()
        return [self._routine(r) for r in rows]

    def routine_for_section(self, section, day, period):
        row = self.conn.execute(
            "SELECT * FROM routine WHERE section = ? AND day = ? AND period = ?",
            (section, day, period),
        ).fetchone()
        return self._routine(row)

    def routine_on_day(self, day):
        rows = self.conn.execute("SELECT * FROM routine WHERE day = ?", (day,)).fetchall()
        return [self._routine(r) for r in rows]

    @staticmethod
    def _routine(row):
        if row is None:
            return None
        return RoutineEntry(row["id"], row["day"], row["period"], row["room_id"],
                            row["section"], row["course"], row["teacher_id"])

    # ---------------- freed slots ----------------
    def add_freed_slot(self, routine_id, date, period, room_id, freed_by):
        cur = self.conn.execute(
            "INSERT INTO freed_slots (routine_id, date, period, room_id, freed_by, freed_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (routine_id, date, period, room_id, freed_by, now_iso()),
        )
        self.conn.commit()
        return FreedSlot(cur.lastrowid, routine_id, date, period, room_id)

    def is_cancelled(self, routine_id, date):
        row = self.conn.execute(
            "SELECT 1 FROM freed_slots WHERE routine_id = ? AND date = ?", (routine_id, date)
        ).fetchone()
        return row is not None

    def available_slots(self, on_or_after):
        """Freed slots not yet allocated, oldest (chronologically next) first."""
        rows = self.conn.execute(
            "SELECT * FROM freed_slots WHERE status = 'available' AND date >= ?"
            " ORDER BY date, period, id",
            (on_or_after,),
        ).fetchall()
        return [self._slot(r) for r in rows]

    def slots_on_date(self, date):
        rows = self.conn.execute(
            "SELECT * FROM freed_slots WHERE date = ?", (date,)
        ).fetchall()
        return [self._slot(r) for r in rows]

    def claim_slot(self, slot_id):
        """Optimistic lock: only one caller can move a slot to 'allocated'."""
        cur = self.conn.execute(
            "UPDATE freed_slots SET status = 'allocated' WHERE id = ? AND status = 'available'",
            (slot_id,),
        )
        self.conn.commit()
        return cur.rowcount == 1

    @staticmethod
    def _slot(row):
        return FreedSlot(row["id"], row["routine_id"], row["date"], row["period"],
                         row["room_id"], row["status"])

    # ---------------- requests (FCFS queues) ----------------
    def add_request(self, req):
        req.created_at = now_iso()
        cur = self.conn.execute(
            "INSERT INTO booking_requests (requester_id, section, course, kind, room_id, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (req.requester_id, req.section, req.course, req.kind, req.room_id, req.created_at),
        )
        self.conn.commit()
        req.id = cur.lastrowid
        return req

    def pending_requests(self, kind, room_id=None):
        sql = "SELECT * FROM booking_requests WHERE status = 'pending' AND kind = ?"
        params = [kind]
        if room_id is not None:
            sql += " AND room_id = ?"
            params.append(room_id)
        sql += " ORDER BY created_at, id"
        return [self._request(r) for r in self.conn.execute(sql, params).fetchall()]

    def requests_of_user(self, user_id):
        rows = self.conn.execute(
            "SELECT * FROM booking_requests WHERE requester_id = ? ORDER BY id DESC", (user_id,)
        ).fetchall()
        return [self._request(r) for r in rows]

    def mark_fulfilled(self, request_id):
        self.conn.execute(
            "UPDATE booking_requests SET status = 'fulfilled', fulfilled_at = ? WHERE id = ?",
            (now_iso(), request_id),
        )
        self.conn.commit()

    @staticmethod
    def _request(row):
        return BookingRequest(row["requester_id"], row["section"], row["course"], row["kind"],
                              row["room_id"], row["id"], row["status"], row["created_at"])

    # ---------------- bookings ----------------
    def create_booking(self, request_id, slot_id):
        cur = self.conn.execute(
            "INSERT INTO bookings (request_id, slot_id, created_at) VALUES (?, ?, ?)",
            (request_id, slot_id, now_iso()),
        )
        self.conn.commit()
        return Booking(cur.lastrowid, request_id, slot_id)

    def booking_exists_for_section(self, section, date, period):
        row = self.conn.execute(
            "SELECT 1 FROM bookings b"
            " JOIN booking_requests r ON r.id = b.request_id"
            " JOIN freed_slots s ON s.id = b.slot_id"
            " WHERE r.section = ? AND s.date = ? AND s.period = ?",
            (section, date, period),
        ).fetchone()
        return row is not None

    def booking_for_request(self, request_id):
        row = self.conn.execute(
            "SELECT s.* FROM bookings b JOIN freed_slots s ON s.id = b.slot_id"
            " WHERE b.request_id = ?", (request_id,)
        ).fetchone()
        return self._slot(row) if row else None

    def booking_on_slot(self, slot_id):
        row = self.conn.execute(
            "SELECT r.* FROM bookings b JOIN booking_requests r ON r.id = b.request_id"
            " WHERE b.slot_id = ?", (slot_id,)
        ).fetchone()
        return self._request(row) if row else None

    # ---------------- notifications ----------------
    def add_notification(self, user_id, message):
        self.conn.execute(
            "INSERT INTO notifications (user_id, message, created_at) VALUES (?, ?, ?)",
            (user_id, message, now_iso()),
        )
        self.conn.commit()

    def notifications_of(self, user_id):
        return self.conn.execute(
            "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC", (user_id,)
        ).fetchall()

    def unread_count(self, user_id):
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM notifications WHERE user_id = ? AND is_read = 0",
            (user_id,),
        ).fetchone()
        return row["n"]

    def mark_all_read(self, user_id):
        self.conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,))
        self.conn.commit()

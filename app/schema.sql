-- RUET SyncSlot database schema (SQLite)
DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS booking_requests;
DROP TABLE IF EXISTS freed_slots;
DROP TABLE IF EXISTS routine;
DROP TABLE IF EXISTS rooms;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    full_name     TEXT    NOT NULL,
    email         TEXT    NOT NULL,
    role          TEXT    NOT NULL CHECK (role IN ('admin', 'teacher', 'cr')),
    section       TEXT
);

CREATE TABLE rooms (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL CHECK (kind IN ('classroom', 'lab'))
);

-- Static weekly routine (Module 1: Routine Baseline)
CREATE TABLE routine (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    day        TEXT    NOT NULL,
    period     INTEGER NOT NULL,
    room_id    INTEGER NOT NULL REFERENCES rooms(id),
    section    TEXT    NOT NULL,
    course     TEXT    NOT NULL,
    teacher_id INTEGER REFERENCES users(id),
    UNIQUE (day, period, room_id),
    UNIQUE (day, period, section)
);

-- A routine class cancelled on a specific date (Module 3)
CREATE TABLE freed_slots (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    routine_id INTEGER NOT NULL REFERENCES routine(id),
    date       TEXT    NOT NULL,
    period     INTEGER NOT NULL,
    room_id    INTEGER NOT NULL REFERENCES rooms(id),
    freed_by   INTEGER NOT NULL REFERENCES users(id),
    freed_at   TEXT    NOT NULL,
    status     TEXT    NOT NULL DEFAULT 'available'
               CHECK (status IN ('available', 'allocated')),
    UNIQUE (routine_id, date)
);

-- FCFS queues (Module 2): kind = 'any' or 'specific'
CREATE TABLE booking_requests (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    requester_id INTEGER NOT NULL REFERENCES users(id),
    section      TEXT    NOT NULL,
    course       TEXT    NOT NULL,
    kind         TEXT    NOT NULL CHECK (kind IN ('any', 'specific')),
    room_id      INTEGER REFERENCES rooms(id),
    status       TEXT    NOT NULL DEFAULT 'pending'
                 CHECK (status IN ('pending', 'fulfilled', 'cancelled')),
    created_at   TEXT    NOT NULL,
    fulfilled_at TEXT
);

CREATE TABLE bookings (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER NOT NULL UNIQUE REFERENCES booking_requests(id),
    slot_id    INTEGER NOT NULL UNIQUE REFERENCES freed_slots(id),
    created_at TEXT    NOT NULL
);

-- In-app notifications (Module 5)
CREATE TABLE notifications (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    message    TEXT    NOT NULL,
    created_at TEXT    NOT NULL,
    is_read    INTEGER NOT NULL DEFAULT 0
);

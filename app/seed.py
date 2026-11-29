"""Demo data: users, rooms and a static weekly CSE routine (Module 1)."""
from .config import WORKING_DAYS

USERS = [
    # username, password, full name, role, section
    ("admin", "admin123", "Department Admin", "admin", None),
    ("rahman", "teacher123", "Dr. A. Rahman", "teacher", None),
    ("akter", "teacher123", "Ms. S. Akter", "teacher", None),
    ("hasan", "teacher123", "Mr. M. Hasan", "teacher", None),
    ("cr_a", "cr123", "CR Section A", "cr", "CSE-22-A"),
    ("cr_b", "cr123", "CR Section B", "cr", "CSE-22-B"),
    ("cr_c", "cr123", "CR Section C", "cr", "CSE-22-C"),
]

ROOMS = [
    ("Room 301", "classroom"),
    ("Room 302", "classroom"),
    ("Room 303", "classroom"),
    ("CSE Lab 1", "lab"),
    ("CSE Lab 2", "lab"),
]

# period, room, section, course, teacher (same theory classes every day)
DAILY = [
    (1, "Room 301", "CSE-22-A", "CSE 3201", "rahman"),
    (1, "Room 302", "CSE-22-B", "CSE 3203", "akter"),
    (2, "Room 301", "CSE-22-B", "CSE 3201", "rahman"),
    (2, "Room 303", "CSE-22-C", "CSE 3205", "hasan"),
    (3, "Room 302", "CSE-22-A", "CSE 3203", "akter"),
    (4, "Room 303", "CSE-22-B", "CSE 3205", "hasan"),
    (4, "Room 301", "CSE-22-C", "CSE 3201", "rahman"),
    (5, "Room 302", "CSE-22-C", "CSE 3203", "akter"),
]

# afternoon sessionals: day index -> (room, section, course, teacher)
LABS = {
    0: ("CSE Lab 2", "CSE-22-A", "CSE 3206", "hasan"),
    1: ("CSE Lab 1", "CSE-22-B", "CSE 3210", "akter"),
    2: ("CSE Lab 2", "CSE-22-C", "CSE 3206", "hasan"),
    3: ("CSE Lab 1", "CSE-22-A", "CSE 3210", "akter"),
    4: ("CSE Lab 2", "CSE-22-B", "CSE 3206", "hasan"),
}


def seed(repo):
    users = {}
    for username, password, name, role, section in USERS:
        users[username] = repo.add_user(username, password, name,
                                        f"{username}@cse.ruet.ac.bd", role, section)
    rooms = {name: repo.add_room(name, kind) for name, kind in ROOMS}

    for index, day in enumerate(WORKING_DAYS):
        for period, room, section, course, teacher in DAILY:
            repo.add_routine(day, period, rooms[room], section, course, users[teacher])
        if index in LABS:
            room, section, course, teacher = LABS[index]
            repo.add_routine(day, 7, rooms[room], section, course, users[teacher])

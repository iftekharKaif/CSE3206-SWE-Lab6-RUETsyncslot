"""Integration tests through the Flask test client (seeded demo database)."""
from tests.conftest import next_class


def test_pages_need_login(client):
    for url in ("/", "/routine", "/requests/queue", "/notifications/"):
        assert client.get(url).headers["Location"].endswith("/login")


def test_wrong_password_is_rejected(login):
    assert b"Wrong username or password" in login("cr_a", "nope").data


def test_every_page_renders_for_each_role(client, login):
    for user, pw in (("admin", "admin123"), ("rahman", "teacher123"), ("cr_a", "cr123")):
        login(user, pw)
        for url in ("/", "/routine", "/requests/queue", "/notifications/", "/?date=bad"):
            assert client.get(url).status_code == 200


def test_cr_cannot_open_cancel_page(client, login):
    login("cr_a", "cr123")
    response = client.get("/cancel/", follow_redirects=True)
    assert b"not allowed" in response.data


def test_full_flow_cancel_then_any_room_request(app, client, login, gateway):
    routine_id, day = next_class(app)
    login("rahman", "teacher123")
    assert client.get("/cancel/").status_code == 200
    page = client.post("/cancel/", data={"routine_id": routine_id, "date": day},
                       follow_redirects=True)
    assert b"now available for booking" in page.data

    login("cr_c", "cr123")                 # CSE-22-C has no class in period 1
    page = client.post("/requests/", data={"kind": "any", "course": "CSE 3205 makeup"},
                       follow_redirects=True)
    assert b"Room allocated instantly" in page.data
    assert b"Room 301" in client.get("/requests/").data
    assert b"(makeup)" in client.get(f"/?date={day}").data   # dashboard grid shows it
    assert b"fulfilled" in client.get("/notifications/").data
    gateway.send.assert_called()           # e-mail went through the mocked gateway


def test_clashing_section_stays_queued(app, client, login):
    login("cr_b", "cr123")                 # CSE-22-B has CSE 3203 in period 1
    routine_id, day = next_class(app)
    page = client.post("/requests/", data={"kind": "specific", "room_id": 1, "course": "M"},
                       follow_redirects=True)
    assert b"queued" in page.data
    assert b"CR Section B" in client.get("/requests/queue").data

    login("rahman", "teacher123")
    client.post("/cancel/", data={"routine_id": routine_id, "date": day})
    login("cr_b", "cr123")
    assert b"Pending" in client.get("/requests/").data    # clash: still waiting


def test_builder_error_is_shown(client, login):
    login("rahman", "teacher123")
    page = client.post("/requests/", data={"section": "CSE-22-A"}, follow_redirects=True)
    assert b"Choose" in page.data


def test_cancel_errors_are_flashed(app, client, login):
    routine_id, day = next_class(app)
    login("akter", "teacher123")
    page = client.post("/cancel/", data={"routine_id": routine_id, "date": day},
                       follow_redirects=True)
    assert b"own classes" in page.data


def test_admin_adds_routine_entry_and_duplicate_is_refused(client, login):
    login("admin", "admin123")
    data = {"day": "Sunday", "period": "6", "room_id": "1", "section": "CSE-22-A",
            "course": "CSE 3299", "teacher_id": "2"}
    assert b"Routine entry added" in client.post("/routine", data=data, follow_redirects=True).data
    data["section"] = "CSE-22-B"
    assert b"already busy" in client.post("/routine", data=data, follow_redirects=True).data
    del data["day"]
    assert b"fill in every field" in client.post("/routine", data=data, follow_redirects=True).data


def test_teacher_cannot_add_routine(client, login):
    login("rahman", "teacher123")
    page = client.post("/routine", data={"day": "Sunday"}, follow_redirects=True)
    assert b"not allowed" in page.data


def test_reset_db_cli(app):
    result = app.test_cli_runner().invoke(args=["reset-db"])
    assert "Database reset" in result.output

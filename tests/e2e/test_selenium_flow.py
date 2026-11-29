"""End-to-end UI test with Selenium WebDriver (headless Chrome).

Runs the real Flask server in a background thread and drives it like a user:
teacher frees a slot -> CR requests "any room" -> CR sees the allocation.

Local run:   pytest tests/e2e -m e2e
Optional env: CHROME_BIN, CHROMEDRIVER (paths) if Selenium Manager cannot find them.
"""
import os
import threading

import pytest
from werkzeug.serving import make_server

from app import create_app
from app.config import TestConfig
from tests.conftest import next_class

webdriver = pytest.importorskip("selenium.webdriver")
from selenium.webdriver.common.by import By  # noqa: E402

pytestmark = pytest.mark.e2e


@pytest.fixture
def live_server(tmp_path):
    app = create_app(TestConfig, DATABASE=str(tmp_path / "e2e.db"))
    server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield app, f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture
def browser():
    from selenium.webdriver.chrome.service import Service
    options = webdriver.ChromeOptions()
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
                "--window-size=1366,900"):
        options.add_argument(arg)
    if os.environ.get("CHROME_BIN"):
        options.binary_location = os.environ["CHROME_BIN"]
    service = Service(os.environ["CHROMEDRIVER"],
                      service_args=["--disable-build-check"]) \
        if os.environ.get("CHROMEDRIVER") else Service()
    driver = webdriver.Chrome(options=options, service=service)
    driver.implicitly_wait(3)
    yield driver
    driver.quit()


def login(driver, base, username, password):
    driver.get(base + "/logout")
    driver.find_element(By.ID, "username").send_keys(username)
    driver.find_element(By.ID, "password").send_keys(password)
    driver.find_element(By.ID, "login-btn").click()


def flash_text(driver):
    return " ".join(e.text for e in driver.find_elements(By.CSS_SELECTOR, ".flash"))


def test_teacher_frees_slot_and_cr_gets_it(live_server, browser):
    app, base = live_server
    routine_id, day = next_class(app)

    # 1. Teacher cancels the class -> slot freed
    login(browser, base, "rahman", "teacher123")
    assert "Welcome" in flash_text(browser)
    browser.find_element(By.ID, "nav-cancel").click()
    browser.find_element(By.ID, f"cancel-{routine_id}-{day}").click()
    assert "now available for booking" in flash_text(browser)

    # 2. CR of a free section asks for "any room"
    login(browser, base, "cr_c", "cr123")
    browser.find_element(By.ID, "nav-request").click()
    room_field = browser.find_element(By.ID, "room-field")
    assert room_field.value_of_css_property("display") == "none"
    browser.find_element(By.ID, "kind-specific").click()
    assert room_field.value_of_css_property("display") == "block"  # toggle shows room picker
    browser.find_element(By.ID, "kind-any").click()
    browser.find_element(By.ID, "course").send_keys("CSE 3205 makeup")
    browser.find_element(By.ID, "submit-request").click()
    assert "Room allocated instantly" in flash_text(browser)
    assert "Fulfilled" in browser.find_element(By.ID, "my-requests").text

    # 3. Notification arrived and the dashboard grid shows the makeup class
    assert browser.find_element(By.ID, "unread").text == "1"
    browser.find_element(By.ID, "nav-notifications").click()
    assert "fulfilled" in browser.find_element(By.ID, "inbox").text
    browser.get(f"{base}/?date={day}")
    assert "CSE 3205 makeup" in browser.find_element(By.ID, "occupancy-grid").text

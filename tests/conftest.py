"""Shared pytest fixtures for the ShopCart test suite.

How the suite is wired
----------------------
* ``shop``            - the Flask application module (imported in-process, unmodified).
* ``_isolated_data_dir`` / ``fresh_data`` - the app's JSON "database" is redirected to a
  temporary folder and re-seeded before *every* test, so tests never touch ``data/`` and
  never depend on each other.
* ``live_server``     - the real Flask app served on a free local port in a background thread.
* ``driver``          - a fresh Selenium browser per UI test (chrome / firefox / edge).
* page / session fixtures - ready-made Page Objects and "already logged in" starting points.
"""
import logging
import os
import re
import shutil
from pathlib import Path
from threading import Thread

import pytest
from werkzeug.serving import make_server

from tests.pages.admin_dashboard_page import AdminDashboardPage
from tests.pages.admin_login_page import AdminLoginPage
from tests.pages.home_page import HomePage
from tests.pages.login_page import LoginPage
from tests.pages.support_page import SupportPage
from tests.utils import data_helpers
from tests.utils.driver_factory import SUPPORTED_BROWSERS, create_driver

TESTS_DIR = Path(__file__).resolve().parent
REPORTS_DIR = Path(os.getenv("REPORTS_DIR", TESTS_DIR.parent / "reports"))
SCREENSHOT_DIR = REPORTS_DIR / "screenshots"


# --------------------------------------------------------------------- CLI options
def pytest_addoption(parser):
    parser.addoption(
        "--browser",
        action="store",
        default=os.getenv("BROWSER", "chrome").lower(),
        choices=SUPPORTED_BROWSERS,
        help="Browser used by the Selenium tests (default: chrome, or $BROWSER).",
    )
    parser.addoption(
        "--headed",
        action="store_true",
        default=os.getenv("HEADED", "").lower() in {"1", "true", "yes"},
        help="Show the browser window instead of running headless (or set HEADED=1).",
    )


def pytest_collection_modifyitems(items):
    """Tag tests by location so `pytest -m unit` and `pytest -m ui` just work.

    Anything under tests/ui is a browser test; every other test (including any suite that lives
    outside this folder, e.g. pytests/tests) is treated as a unit test.
    """
    ui_dir = TESTS_DIR / "ui"
    for item in items:
        path = Path(str(item.fspath)).resolve()
        item.add_marker(pytest.mark.ui if ui_dir in path.parents else pytest.mark.unit)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Save a screenshot + URL whenever a UI test fails (uploaded as a CI artifact)."""
    outcome = yield
    report = outcome.get_result()
    driver = item.funcargs.get("driver") if hasattr(item, "funcargs") else None
    if report.when == "call" and report.failed and driver is not None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", item.nodeid)
        try:
            driver.save_screenshot(str(SCREENSHOT_DIR / f"{stem}.png"))
            (SCREENSHOT_DIR / f"{stem}.url.txt").write_text(driver.current_url, encoding="utf-8")
        except Exception:  # the browser may already be gone - never mask the real failure
            pass


# --------------------------------------------------------------- application + data
@pytest.fixture(scope="session")
def shop():
    """The ShopCart Flask module, imported exactly as shipped."""
    import app as shop_module

    shop_module.app.config.update(TESTING=True)
    return shop_module


@pytest.fixture(scope="session", autouse=True)
def _isolated_data_dir(shop, tmp_path_factory):
    """Point the app's JSON files and upload folder at a temp directory for the whole session."""
    data_dir = tmp_path_factory.mktemp("shopcart-data")
    uploads_dir = data_dir / "uploads"
    uploads_dir.mkdir()
    patcher = pytest.MonkeyPatch()
    patcher.setattr(shop, "DATA_PATH", str(data_dir / "products.json"))
    patcher.setattr(shop, "ORDERS_PATH", str(data_dir / "orders.json"))
    patcher.setattr(shop, "CALLING_CODES_PATH", str(data_dir / "calling_codes.json"))
    patcher.setattr(shop, "UPLOAD_FOLDER", str(uploads_dir))
    yield data_dir
    patcher.undo()


@pytest.fixture(autouse=True)
def fresh_data(_isolated_data_dir):
    """Reset products / orders / calling codes to the known seed before every test."""
    for name in data_helpers.SEED_FILES:
        shutil.copyfile(data_helpers.TEST_DATA_DIR / name, _isolated_data_dir / name)
    for leftover in (_isolated_data_dir / "uploads").glob("*"):
        leftover.unlink()
    return _isolated_data_dir


@pytest.fixture
def seed_orders(shop):
    """Factory: ``seed_orders(order1, order2, ...)`` replaces the orders 'database'."""

    def _seed(*orders):
        data_helpers.write_json(shop.ORDERS_PATH, list(orders))
        return list(orders)

    return _seed


@pytest.fixture
def stored_orders(shop):
    """Callable that returns the orders currently saved by the application."""
    return lambda: data_helpers.read_json(shop.ORDERS_PATH)


@pytest.fixture
def stored_products(shop):
    return lambda: data_helpers.read_json(shop.DATA_PATH)


@pytest.fixture
def admin_password(shop):
    return shop.ADMIN_PASSWORD


# --------------------------------------------------------------------- live server
@pytest.fixture(scope="session")
def base_url(shop):
    """Serve the real Flask app on a free port for the browser tests."""
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    server = make_server("127.0.0.1", 0, shop.app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=5)


# ------------------------------------------------------------------------- browser
@pytest.fixture
def driver(request, base_url):
    browser = request.config.getoption("--browser")
    headless = not request.config.getoption("--headed")
    web_driver = create_driver(browser, headless=headless)
    yield web_driver
    web_driver.quit()


# ---------------------------------------------------------------------- page objects
@pytest.fixture
def home_page(driver, base_url):
    return HomePage(driver, base_url)


@pytest.fixture
def login_page(driver, base_url):
    return LoginPage(driver, base_url)


@pytest.fixture
def support_page(driver, base_url):
    return SupportPage(driver, base_url)


@pytest.fixture
def admin_login_page(driver, base_url):
    return AdminLoginPage(driver, base_url)


# ------------------------------------------------------------- ready-made sessions
@pytest.fixture
def customer_home(login_page):
    """A customer who is already logged in (phone 9849008172), standing on the home page."""
    login_page.open()
    return login_page.login(data_helpers.DEFAULT_COUNTRY, data_helpers.DEFAULT_PHONE)


@pytest.fixture
def admin_dashboard(admin_login_page, admin_password):
    """An admin who is already signed in, standing on the dashboard."""
    admin_login_page.open()
    return admin_login_page.sign_in(admin_password)

# ShopCart – Test Automation (pytest + Selenium + Git)

Automated unit and browser (UI) tests for the **ShopCart** Flask application.

| Tool | Used for |
|---|---|
| **pytest** | test runner, fixtures, markers |
| **Selenium WebDriver** | browser UI automation (Chrome / Firefox / Edge) |
| **Page Object Model** | locators + interactions live in `tests/pages/`, assertions live in the tests |
| **Git + GitHub** | issues, branches, pull requests |
| **GitHub Actions** | runs the suite on every push and pull request |

---

## 1. Setup guide

### Prerequisites
* **Python 3.9+** (3.12 recommended) – check with `python --version`
* **Git**
* **Google Chrome** (default) – or Firefox / Edge
* Internet access on the first run (Selenium downloads the matching browser driver automatically)

### Step by step

```bash
# 1. Clone your private repository and enter it
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate            # macOS / Linux
.venv\Scripts\Activate.ps1           # Windows PowerShell
.venv\Scripts\activate.bat           # Windows cmd

# 3. Install the app + test dependencies
pip install -r requirements-test.txt

# 4. Run everything
pytest
```

> You do **not** have to start the application yourself. The test suite starts the real Flask app
> on a free local port, and shuts it down afterwards. It also uses a temporary copy of the JSON data,
> so your real `data/` folder is never modified.

### How this fits with the existing `pytests/` folder
The repository contains two test folders and **both are kept**:

| Folder | What it is | Run it with |
|---|---|---|
| `pytests/` | the original backend suite (148 tests, templates mocked) | `pytest pytests` |
| `tests/` | unit + Selenium UI framework (POM, fixtures, CI) | `pytest tests` |

Running plain `pytest` from the repository root runs **both**; `pytest -m unit` runs both unit suites (349 tests), `pytest -m ui` runs the browser tests (202).
Always run pytest from the repository root (where `app.py` and `pytest.ini` are). Do not copy `pytests/tests/` over `tests/`: the two `conftest.py` files are different.

### Common commands

| Goal | Command |
|---|---|
| Everything | `pytest` |
| Unit tests only (fast, no browser) | `pytest -m unit` |
| Browser tests only | `pytest -m ui` |
| Quick sanity check | `pytest -m smoke` |
| Long multi-page journeys | `pytest -m e2e` |
| Watch the browser | `pytest -m ui --headed` |
| Use Firefox / Edge | `pytest -m ui --browser firefox` (or `edge`) |
| One file | `pytest tests/ui/test_checkout.py` |
| One test | `pytest tests/ui/test_checkout.py::TestAddressValidation::test_exactly_ten_characters_is_accepted` |
| Match by name | `pytest -k "login and not admin"` |
| HTML report | `pytest -m ui --html=reports/report.html --self-contained-html` |
| Show documented defects | `pytest -m known_defect -rx` |

Environment variable equivalents: `BROWSER=firefox`, `HEADED=1`, `UI_TIMEOUT=15` (explicit-wait seconds).

### Troubleshooting

| Problem | Fix |
|---|---|
| `SessionNotCreatedException` / driver version mismatch | Update the browser, or `pip install -U selenium`. |
| Selenium cannot download a driver (offline/proxy) | Install the driver yourself and set `DRIVER_PATH=/path/to/chromedriver` (and `BROWSER_BINARY=/path/to/browser` if needed). |
| `ModuleNotFoundError: No module named 'app'` | Run `pytest` from the **repository root** (where `app.py` and `pytest.ini` are). |
| PowerShell blocks `Activate.ps1` | `Set-ExecutionPolicy -Scope Process RemoteSigned`, then activate again. |
| Linux without a display | Tests are headless by default – do not pass `--headed`. |
| Tests fail only in CI | Download the **ui-test-results-*** artifact from the workflow run: it contains failure screenshots. |

---

## 2. Project structure

```
.
├── app.py, templates/, static/, data/     # the application under test (unchanged)
├── pytests/                               # original backend suite (kept as-is, collected by pytest.ini)
├── pytest.ini                             # pytest config + marker definitions (tests/ and pytests/tests)
├── requirements-test.txt                  # pytest, selenium, pytest-html (+ app requirements)
├── TESTING.md                             # this guide
├── .github/
│   ├── workflows/tests.yml                # CI: unit job, then UI job on Chrome + Firefox
│   ├── pull_request_template.md
│   └── ISSUE_TEMPLATE/test-task.md
└── tests/
    ├── conftest.py                        # fixtures: live server, data reset, driver, page objects, sessions
    ├── test_data/                         # deterministic seed products / orders / calling codes
    ├── utils/
    │   ├── driver_factory.py              # chrome / firefox / edge, headless switch
    │   └── data_helpers.py                # make_order(), make_item(), product constants
    ├── pages/                             # Page Object Model
    │   ├── base_page.py                   # explicit waits, flash messages, HTML5 validity, alerts, nav
    │   ├── components.py                  # CartPanel (shared by home + product pages)
    │   ├── home_page.py  product_detail_page.py  login_page.py  checkout_page.py
    │   ├── confirmation_page.py  my_orders_page.py  support_page.py
    │   └── admin_*.py                     # login, dashboard, products, product form, orders, order, brands, codes
    ├── unit/                              # pytest unit + route tests (no browser)
    │   ├── test_text_search.py  test_recommendations.py  test_cart_and_validators.py
    │   ├── test_ratings_and_reviews.py  test_support_assistant.py  test_anomaly_detection.py
    │   └── test_route_validation.py       # Flask test client: server-side validation & access control
    ├── ui/                                # Selenium tests
    │   ├── test_home_page.py  test_search_filter_sort.py  test_product_detail.py  test_cart.py
    │   ├── test_login.py  test_checkout.py  test_my_orders.py  test_support_chat.py
    │   ├── test_admin_login.py  test_admin_dashboard.py  test_admin_products.py
    │   ├── test_admin_orders.py  test_admin_brands_and_codes.py
    │   └── test_end_to_end.py
    └── test_ai_features.py                # the project's original 3 unit tests (kept)
```

### How the framework works
* **Isolation** – `conftest.py` redirects the app's JSON files to a temp folder and re-seeds them before *every* test. Tests can run in any order and never leave data behind.
* **Live server** – the real Flask app is served in a background thread (`base_url` fixture); the browser talks to it exactly like a user would.
* **Fresh browser per test** – the `driver` fixture creates and always quits a browser; a screenshot is saved to `reports/screenshots/` when a UI test fails.
* **Page Object Model** – tests never contain locators. `CheckoutPage.place_order()` etc. hide the clicking; tests only assert (`assert confirmation.total() == ...`).
* **Explicit waits only** – every wait is a `WebDriverWait` condition (URL, staleness after navigation, flash text, alert present). No `time.sleep`.
* **Auto markers** – anything under `tests/ui` is marked `ui`, everything else `unit`.

### Adding a new test (the 3-step recipe)
1. **New page?** Add `tests/pages/<name>_page.py` extending `BasePage` (locators as class attributes, one method per user action).
2. **Need a ready-made state?** Add a fixture in `conftest.py` (e.g. a logged-in customer) or build data with `seed_orders(make_order(...))`.
3. **Write the test** in `tests/ui/test_<feature>.py` – call page methods, then `assert`.

### Known application defects (documented as strict `xfail`)
These tests describe the *correct* behaviour and are expected to fail until the app is fixed. When a defect is fixed the test turns "XPASS" and fails the build, reminding you to remove the marker.

| Test | Defect |
|---|---|
| `test_related_term_search_finds_semantically_similar_product` | Search banner promises related-term matching, but a substring filter runs first so "warm jacket" never finds a hoodie. |
| `test_price_sort_is_kept_while_searching` | Searching re-ranks by relevance and discards the selected price sort. |
| `test_server_rejects_address_shorter_than_ten_characters` | The 10-character minimum is enforced only by the browser. |
| `test_feedback_is_refused_for_undelivered_orders` | Feedback is hidden in the UI before delivery but accepted by the server for any order status. |
| `test_dashboard_offers_a_sign_out_control` | No page links to `/admin/logout`, although HOW_TO_USE.txt says admins can log out. |

---

## 3. Continuous integration (GitHub Actions)

`.github/workflows/tests.yml` runs on **every push (including merges to `main`) and every pull request**:

1. **Unit tests** – `pytest -m unit`
2. **Selenium UI tests** – after unit tests pass, headless **Chrome and Firefox** in parallel (`fail-fast: false`)

JUnit XML, an HTML report and failure screenshots are uploaded as workflow artifacts.

**Recommended repository settings** (Settings → Branches → add rule for `main`):
* Require a pull request before merging, with 1 approval
* Require status checks to pass: `Unit tests`, `Selenium UI tests (chrome)`, `Selenium UI tests (firefox)`

---

## 4. Git & GitHub workflow (team of two)

### One-time setup
1. Create a **private** repository, push this project to `main`.
2. *Settings → Collaborators* → add your group member.
3. *Settings → Branches* → protect `main` (see above).
4. Create the issues below, assign each to a member, and label them `testing`.

### Suggested issues (split between Member A and Member B)

| # | Issue | Suggested owner |
|---|---|---|
| 1 | Repo setup: private repo, collaborators, branch protection, README/TESTING docs | A |
| 2 | Framework: `conftest.py` fixtures, driver factory, data isolation, `pytest.ini` | A |
| 3 | CI: GitHub Actions workflow (unit + UI jobs, artifacts) | B |
| 4 | Unit tests: search, recommendations, related products | A |
| 5 | Unit tests: cart maths, validators, ratings, review summary | B |
| 6 | Unit tests: support bot, anomaly detection, route validation | A |
| 7 | POM: base page, components, storefront pages | A |
| 8 | POM: checkout, orders, support, login pages | B |
| 9 | UI tests: search / filter / sort / product detail | A |
| 10 | UI tests: cart, login, checkout | B |
| 11 | UI tests: My Orders, feedback, support chat | A |
| 12 | POM + UI tests: admin login, dashboard, products | B |
| 13 | POM + UI tests: admin orders, brands, calling codes | A |
| 14 | End-to-end journeys + defect (`xfail`) tests | B |
| 15 | Final review: run on Chrome + Firefox, fix flakiness, finalise docs | A + B |

### Day-to-day flow
```bash
git checkout main && git pull
git checkout -b feature/12-admin-product-tests      # one branch per issue
# ... write code, run: pytest -m "unit or smoke"
git add . && git commit -m "Add admin product UI tests (#12)"
git push -u origin feature/12-admin-product-tests
```
Open a pull request (the template pre-fills a checklist), write `Closes #12`, ask your teammate to review. Merge when CI is green; the merge triggers the workflow again on `main`.

---

## 5. Coverage at a glance

| Area | Unit / route tests | Selenium tests |
|---|---|---|
| Search, filters, sorting | scoring, synonyms, limits | search, brand/rating filters, sort, XSS escaping |
| Product detail & reviews | ratings, reviews, summary | details, reviews, carousel, similar products |
| Cart | totals, unknown ids, quantities | add, +/-, remove, totals, cookie persistence |
| Login | digits-only rule, 6-digit boundary | form validity, redirects, logout |
| Checkout & orders | server validation, saved order | summary, address rules (9/10 chars), confirmation, My Orders |
| Feedback | ownership, bad rating | delivered-only form, submit, display |
| Support bot | all answer branches | questions, history limit (6) |
| Admin | access control, CRUD validation | login, dashboard, products, orders, brands, codes |
| Journeys | – | buy → fulfil → review; admin adds product → customer buys |

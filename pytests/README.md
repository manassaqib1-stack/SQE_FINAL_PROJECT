# Flask Application - Organized Pytest Suite

## Folder structure

```text
project/
├── app.py
├── pytest.ini
├── requirements-test.txt
└── tests/
    ├── conftest.py
    ├── test_storage.py
    ├── test_business_logic.py
    ├── test_customer_auth.py
    ├── test_cart_checkout_orders.py
    └── test_admin.py
```

Keep your actual Flask application file named `app.py` in the project root.
Copy the `tests` folder, `pytest.ini`, and `requirements-test.txt` into that
same project root.

## Install

```bash
pip install -r requirements-test.txt
```

## Run all tests

```bash
pytest
```

## Run one category

```bash
pytest tests/test_storage.py
pytest tests/test_business_logic.py
pytest tests/test_customer_auth.py
pytest tests/test_cart_checkout_orders.py
pytest tests/test_admin.py
```

## Coverage

```bash
pytest --cov=app --cov-report=term-missing
```

`conftest.py` contains shared fixtures and helper functions. The tests use
temporary JSON files and mock template rendering, so the real JSON data files
are not intentionally modified. These tests have been organized from the
previously generated test suite; they have not been executed against your
local application, so adjust any assumptions if your app's actual function
signatures or route behavior differ.

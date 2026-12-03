import pytest


def pytest_collection_modifyitems(items):
    """Tag every test under tests/api with the `api` marker so `pytest -m api` works."""
    for item in items:
        if "tests/api" in str(item.fspath).replace("\\", "/"):
            item.add_marker(pytest.mark.api)

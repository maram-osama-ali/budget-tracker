
import time
import pytest


def _login(client, user_id=1):
    with client.session_transaction() as sess:
        sess["user_id"] = user_id


PAGES = [
    "/",
    "/auth/",
    "/profile/",
    "/dashboard/",
    "/expenses/",
    "/expenses/add",
    "/groups/",
    "/notifications/",
    "/notifications/settings",
    "/categories/",
    "/categories/add",
    "/income/",
    "/income/add",
    "/search/",
    "/budgets/",
    "/budgets/add",
    "/reports/",
]


@pytest.mark.parametrize("path", PAGES)
def test_pages_response_time(client, path):
    if path != "/auth/":
        _login(client)

    start = time.perf_counter()
    response = client.get(path)
    elapsed = time.perf_counter() - start

    assert response.status_code in (200, 302), f"{path} returned {response.status_code}"
    assert elapsed < 1.0, f"{path} took {elapsed:.3f} seconds"

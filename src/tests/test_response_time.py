import time


def _login(client, user_id=1):
    with client.session_transaction() as sess:
        sess["user_id"] = user_id


def test_expense_index_response_time(client):
    _login(client)
    start = time.perf_counter()
    response = client.get("/expenses/")
    elapsed = time.perf_counter() - start
    assert response.status_code == 200
    assert elapsed < 1.0


def test_dashboard_response_time(client):
    _login(client)
    start = time.perf_counter()
    response = client.get("/dashboard/")
    elapsed = time.perf_counter() - start
    assert response.status_code == 200
    assert elapsed < 1.0

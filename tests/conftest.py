import pytest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app


@pytest.fixture
def client():
    app.config['TESTING'] = True
    test_client = app.test_client()
    with test_client.session_transaction() as session:
        session["user_id"] = 1
    return test_client
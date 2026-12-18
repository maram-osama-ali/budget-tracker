from app import create_app


def test_create_app_with_test_config():
    app = create_app(test_config={
        "TESTING": True,
        "SECRET_KEY": "custom-test-key"
    })

    assert app.testing is True
    assert app.config["SECRET_KEY"] == "custom-test-key"


def test_create_app_registers_blueprints():
    app = create_app(test_config={
        "TESTING": True,
        "SECRET_KEY": "test-secret-key"
    })

    registered_blueprints = app.blueprints.keys()

    assert "auth" in registered_blueprints
    assert "profile" in registered_blueprints
    assert "expense" in registered_blueprints
    assert "group" in registered_blueprints


def test_development_config():
    from config import DevelopmentConfig

    app = create_app(DevelopmentConfig)

    assert app.config["DEBUG"] is True
    assert app.config["TESTING"] is False


def test_testing_config():
    from config import TestingConfig

    app = create_app(TestingConfig)

    assert app.config["TESTING"] is True
    assert app.config["DEBUG"] is False


def test_production_config():
    from config import ProductionConfig

    app = create_app(ProductionConfig)

    assert app.config["DEBUG"] is False
    assert app.config["TESTING"] is False

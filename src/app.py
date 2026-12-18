
"""BridgeBudget application factory (MVC with Flask Blueprints)."""

from datetime import timedelta

from flask import (
    Flask,
    render_template,
    redirect,
    url_for,
    session,
    request
)

import config

from controllers.auth_controller import auth_bp
from controllers.profile_controller import profile_bp
from controllers.expense_controller import expense_bp
from controllers.group_controller import group_bp
from controllers.notification_controller import notification_bp
from controllers.category_controller import category_bp
from controllers.income_controller import income_bp
from controllers.search_controller import search_bp
from controllers.settlement_controller import settlement_bp


def create_app(config_class=None, test_config=None):
    """Create and configure the Flask application."""

    app = Flask(__name__)

    if config_class is None:
        config_class = config.DevelopmentConfig

    app.config.from_object(config_class)

    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(
        minutes=config.SESSION_TIMEOUT_MINUTES
    )

    if test_config is not None:
        app.config.update(test_config)

    # Register all application blueprints.
    blueprints = (
        auth_bp,
        profile_bp,
        expense_bp,
        group_bp,
        notification_bp,
        category_bp,
        income_bp,
        search_bp,
        settlement_bp
    )

    for blueprint in blueprints:
        app.register_blueprint(blueprint)

    # Global authentication protection.
    @app.before_request
    def require_login():
        endpoint = request.endpoint

        if endpoint == "static":
            return None

        if endpoint and endpoint.startswith("auth."):
            return None

        if not session.get("user_id"):
            return redirect(url_for("auth.login"))

        return None

    @app.route("/")
    def home():
        return render_template("index.html")

    return app


# Keep compatibility with the existing project entry point.
app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
